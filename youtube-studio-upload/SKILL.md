---
name: youtube-studio-upload
description: "Upload videos (.mp4) and timed subtitles (.srt) to YouTube Studio through a visible dedicated browser, with chaptered descriptions, channel verification, completed-media checks and visibility, schedule and optional playlist order verification. Use for YouTube アップロード, YouTube Studio 投稿, 動画公開, 字幕アップロード, 公開予約, アップロード確認, or upload to YouTube. Not for video production, YouTube Data API bulk automation, live streaming, or channel administration."
argument-hint: "動画 (.mp4)、チャンネル名、公開範囲 (Unlisted/Private/Draft/Public)、子ども向け設定。予約時は日時とタイムゾーン。任意で字幕 (.srt) と言語、ログイン用メールアドレス、再生リストと動画順、終了画面の対象とリンク先"
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  author: yamapan (https://github.com/aktsmm)
---

# YouTube Studio Upload

Upload one or more `.mp4` videos and optional `.srt` subtitle files through YouTube Studio in a visible, dedicated browser profile while preserving authentication, channel accuracy, and explicit publish boundaries.

## When to Use

- User asks to upload one or more local `.mp4` videos to YouTube / YouTube Studio (`YouTube アップロード`, `YouTubeに上げて`, `YouTube Studio 投稿`, `字幕付きで公開`)
- User wants viewer-friendly titles, timestamped chapter descriptions, `.srt` subtitle attachment, and verified final URLs via browser automation

## Safety Gates (Always Enforce)

- **Credentials stay with the user**: Never ask for passwords, passkeys, or MFA codes in chat. Launch a visible browser with a dedicated persistent profile (`--user-data-dir=<dedicated-profile>`), enter only a known sign-in email if provided, then pause and let the user finish authentication in the browser. After auth, check URL only before interacting.
- **Confirm before publishing**: Before uploading, confirm in one round: (1) target video file(s) and `.srt` files, (2) target channel name, (3) visibility (`Unlisted` / `Private` / `Draft` / `Public`; default recommendation `Unlisted`), and (4) audience setting (`Not made for kids`). Never select `Public` without explicit approval.
- **Verify active channel before every upload**: A single Google account often owns multiple channels (personal + Brand Accounts). Read `#entity-name` in YouTube Studio and verify it matches the requested channel before opening the upload dialog.
- **Serialize form writes**: Fill title, description, audience radio, and language dropdown one action at a time — never batch text input or editing clicks in parallel.
- **Durable verification**: Require a completed file-body transfer and processing, nonzero playable duration, and saved title/video ID/visibility (and exact scheduled time/timezone when applicable) after reload; an upload link or cached Content row alone is not success. Recheck after every later metadata change; unresolved processing remains pending.
- **State-preserving edits**: Before changing an existing video's metadata, record visibility and schedule; preserve them unless the user approves a change. Never delete or re-upload a suspect draft without approval and state reconciliation.
- **Artifact cleanup**: Remove temporary browser snapshots/console logs generated in the working directory (such as `.playwright-mcp/` files created during the run) so signed-in metadata does not leak into synced folders or repos.

## Workflow

1. **Collect inputs & approval**: Confirm video/SRT file paths, target channel, visibility, audience setting, and sign-in email (if not already authenticated). Draft viewer-friendly YouTube copy — avoid dry internal-spec titles; use a clear problem-first hook, scannable chapters (`0:00 ...`) matching verified scene starts, concise highlights, official doc links, and relevant hashtags — and keep titles within 100 characters.
2. **Launch or reuse dedicated headed browser**: Start a dedicated CDP-enabled browser profile (e.g., port `9222`, separate `--user-data-dir`) pointing to `https://studio.youtube.com`. Close any startup sync-confirmation dialog tab so the Studio tab is active.
3. **Authenticate & verify channel**: If redirected to Google Sign-In, enter the known email and hand off password/passkey/MFA to the user. Once in Studio, inspect `#entity-name` (and the account switcher if mismatched) to confirm the exact target channel and record `<channelId>`.
4. **Upload each video & `.srt` caption**: Navigate directly to `https://studio.youtube.com/channel/<channelId>/videos/upload?d=ud`, upload the `.mp4`, fill title/description/audience, **set Video Language under "Show more" in Step 1** (required to enable subtitle upload in Step 2), advance to Step 2 and attach the `.srt` with timing. Keep the dialog until file transfer is complete; finish only with the approved visibility/schedule.
5. **Read back & clean up**: Reload `https://studio.youtube.com/channel/<channelId>/videos/upload`, inspect the saved rows and final playable media/processing state, reopen captions to confirm the manual language track, and compare schedule/visibility with the approval. If an already-authorized read-only API connection exists, use its status/duration as corroboration rather than a stale UI row; do not acquire API permissions implicitly. Remove session snapshot/log files and report verified URLs separately from pending/failed items.

## Key References

- Detailed Studio UI steps, selectors, `.srt` upload sequence, batch visibility and playlist checks: [references/upload-workflow.md](references/upload-workflow.md)
