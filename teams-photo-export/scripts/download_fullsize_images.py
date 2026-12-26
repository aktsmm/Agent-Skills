"""Download original-size inline images from a Teams chat or thread.

Input is a saved messages response (Graph ``{"value": [...]}`` or a WorkIQ
fetch result) that contains ``hostedContents/<id>/$value`` references.
The script borrows the Authorization header that the signed-in Teams Web tab
sends to the media service. The value stays in memory, is never printed or
saved, and is sent only to Teams media hosts.
"""

import argparse
import base64
import binascii
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

MEDIA_HOST_SUFFIXES = (".asyncgw.teams.microsoft.com", ".asm.skype.com")
EXTENSIONS = {"image/jpeg": "jpg", "image/png": "png", "image/gif": "gif", "image/webp": "webp"}


def is_media_url(url: str) -> bool:
    parts = urlsplit(url)
    return parts.scheme == "https" and (parts.hostname or "").endswith(MEDIA_HOST_SUFFIXES)


def image_urls(messages_json: Path, message_ids: set[str]) -> list[str]:
    data = json.loads(messages_json.read_text(encoding="utf-8-sig"))
    if "results" in data:
        data = data["results"][0]["data"]
    messages = data.get("value", [data])
    urls = []
    for message in sorted(messages, key=lambda m: m.get("createdDateTime", "")):
        if message_ids and message.get("id") not in message_ids:
            continue
        content = (message.get("body") or {}).get("content") or ""
        for token in re.findall(r"hostedContents/([^/\"]+)/\$value", content):
            try:
                decoded = base64.b64decode(token + "=" * (-len(token) % 4)).decode("latin-1")
            except binascii.Error:
                continue
            match = re.search(r"url=(https://\S+)", decoded)
            # Message bodies are untrusted: never send the header to another host.
            if match and is_media_url(match.group(1)):
                urls.append(match.group(1))
            else:
                print("skipped: not a Teams media URL")
    return list(dict.fromkeys(urls))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("messages_json", type=Path)
    parser.add_argument("--chat-title", required=True, help="Chat name as shown in the Teams chat list.")
    parser.add_argument("--message-id", action="append", default=[], help="Limit to these messages (repeatable).")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--port", type=int, required=True, help="CDP port of your signed-in Edge.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    urls = image_urls(args.messages_json, set(args.message_id))
    print("images:", len(urls))
    if not urls or args.dry_run:
        return
    args.out.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as playwright:
        context = playwright.chromium.connect_over_cdp(f"http://127.0.0.1:{args.port}").contexts[0]
        page = context.new_page()
        auth = {}

        def remember(request):
            if is_media_url(request.url) and "/v1/objects/" in request.url:
                value = request.all_headers().get("authorization")
                if value:
                    auth["authorization"] = value

        context.on("request", remember)
        try:
            page.goto("https://teams.microsoft.com/v2/", wait_until="domcontentloaded")
            chat = page.get_by_role("treeitem").filter(has_text=args.chat_title)
            chat.first.click(timeout=90_000)
            page.wait_for_timeout(8_000)
            size = page.viewport_size or {"width": 1200, "height": 800}
            page.mouse.move(size["width"] * 0.7, size["height"] * 0.5)
            for _ in range(15):
                if auth:
                    break
                page.mouse.wheel(0, -1500)
                page.wait_for_timeout(2_000)
            if not auth:
                raise SystemExit("No media request seen; scroll the chat until an image is shown and retry.")

            counts = {"saved": 0, "existing": 0, "failed": 0}
            for index, url in enumerate(urls, 1):
                if list(args.out.glob(f"img{index:03d}.*")):
                    counts["existing"] += 1
                    continue
                full = url.replace("/views/imgo", "/views/imgpsh_fullsize_anim")
                response = context.request.get(full, headers=auth, max_redirects=0)
                if not response.ok:
                    response = context.request.get(url, headers=auth, max_redirects=0)
                content_type = response.headers.get("content-type", "").split(";")[0]
                if response.ok and content_type.startswith("image/"):
                    target = args.out / f"img{index:03d}.{EXTENSIONS.get(content_type, 'bin')}"
                    target.write_bytes(response.body())
                    counts["saved"] += 1
                else:
                    counts["failed"] += 1
                    print("failed", index, response.status)
            print(counts)
        finally:
            page.close()


if __name__ == "__main__":
    main()
