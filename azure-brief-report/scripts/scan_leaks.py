"""Scan the azure-brief-report skill for customer identifiers and environment details.

Exit codes: 0 = PASS, 1 = findings (or a required identifier list is missing), 2 = usage error.

Customer identifiers are never stored in the repository. Supply them from outside through
--terms-file (one term per line, '#' starts a comment) and optionally --config (a customer
config whose displayName, tenantId and subscriptionId values are also treated as identifiers).
Findings print a term number or a GUID prefix, never the full identifier.
"""

from __future__ import annotations

import argparse
import io
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from briefkit.forbidden_patterns import find_real_guids, find_repo_pattern_hits  # noqa: E402

SKILL_ROOT = Path(__file__).resolve().parents[1]
PATTERN_DEFINITION_FILE = "scripts/briefkit/forbidden_patterns.py"
EXCLUDED_DIRECTORY_NAMES = {"__pycache__", ".staging", ".superseded", "golden", "raw"}
EXCLUDED_FILE_NAMES = {"summary.json", ".skill-meta.json"}
ALLOWED_PPTX_PARTS = (
    r"\[Content_Types\]\.xml",
    r"_rels/\.rels",
    r"docProps/(?:core|app)\.xml",
    r"ppt/(?:presentation|presProps|viewProps|tableStyles)\.xml",
    r"ppt/_rels/presentation\.xml\.rels",
    r"ppt/(?:slideMasters|slideLayouts|notesMasters|handoutMasters|theme)/[^/]+\.xml",
    r"ppt/(?:slideMasters|slideLayouts|notesMasters|handoutMasters|theme)/_rels/[^/]+\.rels",
)
ALLOWED_PPTX_AUTHORS = {"", "azure-brief-report"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=SKILL_ROOT, help="Skill directory to scan (default: this skill).")
    parser.add_argument("--staged", action="store_true", help="Scan the git index instead of the working tree.")
    parser.add_argument("--repo", type=Path, help="Repository root for --staged (default: git top level of --root).")
    parser.add_argument("--allow-path", action="append", default=[], help="Extra repo-relative path prefix allowed in --staged mode.")
    parser.add_argument("--terms-file", type=Path, help="Local, uncommitted list of customer identifiers.")
    parser.add_argument("--config", type=Path, help="Customer config providing displayName and tenant/subscription IDs.")
    parser.add_argument("--require-terms", action="store_true", help="Fail when the terms file is missing or empty.")
    parser.add_argument("--json", type=Path, help="Write the findings as JSON.")
    return parser.parse_args()


def load_terms(args: argparse.Namespace) -> tuple[list[str], list[str]]:
    findings: list[str] = []
    terms: list[str] = []
    if args.terms_file and args.terms_file.is_file():
        for line in args.terms_file.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                terms.append(stripped)
    listed = len(terms)
    if args.require_terms and listed == 0:
        findings.append("terms-missing")
    if args.config:
        config = json.loads(args.config.read_text(encoding="utf-8"))
        terms.append(str(config.get("customer", {}).get("displayName", "")).strip())
        for environment in config.get("environments", []):
            terms.extend(str(environment.get(key, "")).strip() for key in ("tenantId", "subscriptionId"))
    return [term for term in dict.fromkeys(terms) if term], findings


def add(findings: list[dict], path: str, rule: str, detail: str = "") -> None:
    findings.append({"path": path, "rule": rule, "detail": detail})


def scan_text(path: str, text: str, terms: list[str], apply_patterns: bool, findings: list[dict], check_guids: bool = True) -> None:
    lowered_terms = [(index, term.lower()) for index, term in enumerate(terms, start=1)]
    for line_number, line in enumerate(text.splitlines(), start=1):
        lowered = line.lower()
        for index, term in lowered_terms:
            if term in lowered:
                add(findings, path, "customer-term", f"term#{index} line {line_number}")
        if check_guids:
            for guid in find_real_guids(line):
                add(findings, path, "real-guid", f"{guid[:8]}... line {line_number}")
        if apply_patterns:
            for name in find_repo_pattern_hits(line):
                add(findings, path, name, f"line {line_number}")


def scan_pptx(path: str, data: bytes, terms: list[str], findings: list[dict]) -> None:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name in archive.namelist():
            if name.endswith("/"):
                continue
            if name.startswith(("ppt/slides/", "ppt/notesSlides/")):
                add(findings, path, "pptx-contains-slides", name)
                continue
            if not any(re.fullmatch(pattern, name) for pattern in ALLOWED_PPTX_PARTS):
                add(findings, path, "pptx-unexpected-part", name)
                continue
            text = archive.read(name).decode("utf-8", errors="ignore")
            # OOXML structure uses GUIDs everywhere (extension URIs, creation IDs), so only
            # customer terms and environment patterns are checked inside a package.
            scan_text(f"{path}!{name}", text, terms, True, findings, check_guids=False)
            if name == "docProps/core.xml":
                for tag in ("dc:creator", "cp:lastModifiedBy"):
                    match = re.search(rf"<{tag}>(.*?)</{tag}>", text, re.DOTALL)
                    if match and match.group(1).strip() not in ALLOWED_PPTX_AUTHORS:
                        add(findings, path, "pptx-author", tag)


def is_binary(data: bytes) -> bool:
    return b"\x00" in data[:8192]


def check_path_rules(relative: str, findings: list[dict]) -> bool:
    parts = relative.split("/")
    if EXCLUDED_DIRECTORY_NAMES.intersection(parts[:-1]) or parts[-1] in EXCLUDED_FILE_NAMES or parts[-1].endswith(".pyc"):
        add(findings, relative, "excluded-artifact")
        return False
    return True


def scan_blob(relative: str, data: bytes, terms: list[str], findings: list[dict], skill_relative: str) -> None:
    if not check_path_rules(relative, findings):
        return
    if relative.lower().endswith((".pptx", ".pptx.dat")):
        scan_pptx(relative, data, terms, findings)
        return
    if is_binary(data):
        add(findings, relative, "unexpected-binary")
        return
    apply_patterns = skill_relative != PATTERN_DEFINITION_FILE
    scan_text(relative, data.decode("utf-8", errors="ignore"), terms, apply_patterns, findings)


def run_git(repo: Path, *arguments: str) -> bytes:
    result = subprocess.run(["git", "-C", str(repo), *arguments], capture_output=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.decode("utf-8", errors="replace").strip())
    return result.stdout


def git_ignored_paths(root: Path) -> set[str]:
    """Paths under root that git ignores (caches); empty when root is not inside a repository."""
    try:
        output = run_git(root, "ls-files", "--others", "--ignored", "--exclude-standard", "-z")
    except (RuntimeError, OSError):
        return set()
    return {name for name in output.decode("utf-8").split("\0") if name}


def main() -> int:
    args = parse_args()
    terms, findings_rules = load_terms(args)
    findings: list[dict] = [{"path": "", "rule": rule, "detail": "A non-empty --terms-file is required."} for rule in findings_rules]
    root = args.root.resolve()
    scanned = 0

    if args.staged:
        repo = (args.repo or Path(run_git(root, "rev-parse", "--show-toplevel").decode().strip())).resolve()
        skill_prefix = root.relative_to(repo).as_posix().rstrip("/") + "/"
        allowed_prefixes = [skill_prefix, *[prefix.replace("\\", "/") for prefix in args.allow_path]]
        names = run_git(repo, "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z").decode("utf-8").split("\0")
        for name in filter(None, names):
            if not any(name.startswith(prefix) for prefix in allowed_prefixes):
                add(findings, name, "path-not-allowed")
                continue
            data = run_git(repo, "show", f":{name}")
            skill_relative = name[len(skill_prefix):] if name.startswith(skill_prefix) else name
            scan_blob(name, data, terms, findings, skill_relative)
            scanned += 1
    else:
        ignored = git_ignored_paths(root)
        for path in sorted(root.rglob("*")):
            if path.is_file():
                relative = path.relative_to(root).as_posix()
                if relative in ignored:
                    continue
                scan_blob(relative, path.read_bytes(), terms, findings, relative)
                scanned += 1

    result = {"status": "FAIL" if findings else "PASS", "scannedFiles": scanned, "termCount": len(terms), "findings": findings}
    if args.json:
        args.json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"scan_leaks: {result['status']} ({scanned} files, {len(terms)} identifiers, {len(findings)} findings)")
    for finding in findings[:50]:
        print(f"  [{finding['rule']}] {finding['path']} {finding['detail']}".rstrip())
    if len(findings) > 50:
        print(f"  ... {len(findings) - 50} more")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
