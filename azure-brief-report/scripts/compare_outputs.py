"""Compare two sets of generated report deliverables (golden comparison).

Compares Markdown (exact lines), PPTX (slide count, every shape's geometry, text runs, table
cells, notes, selected core properties), JSON (numbers within a relative tolerance, volatile keys
ignored) and PDF (page count and encryption). Differences listed in an approved-differences file
are reported but do not fail the comparison.

Exit codes: 0 = no unapproved differences, 1 = unapproved differences, 2 = usage error.
"""

from __future__ import annotations

import argparse
import difflib
import fnmatch
import json
import math
import re
import sys
from pathlib import Path

DEFAULT_IGNORED_KEYS = {"analyzedAtUtc", "generatedAtUtc", "pdf.byteLength", "pdf.canonicalPptxSha256", "pdf.pdfSha256"}
EXCLUDED_DIRECTORIES = {"raw", "validation", ".staging", ".superseded"}
COMPARED_SUFFIXES = {".md", ".json", ".pptx", ".pdf"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--approved", type=Path, help="JSON list of {file, contains|regex, reason}.")
    parser.add_argument("--amount-tolerance", type=float, default=1e-9)
    parser.add_argument("--ignore-key", action="append", default=[], help="Extra dotted JSON key path to ignore.")
    parser.add_argument("--allow-additive-keys", action="store_true", help="Keys that exist only in the candidate JSON are not differences.")
    parser.add_argument("--json", type=Path, help="Write the result as JSON.")
    return parser.parse_args()


def relative_files(root: Path) -> list[str]:
    names = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in COMPARED_SUFFIXES:
            continue
        relative = path.relative_to(root)
        if EXCLUDED_DIRECTORIES.intersection(relative.parts[:-1]):
            continue
        names.append(relative.as_posix())
    return names


def text_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


def diff_hunks(baseline: list[str], candidate: list[str]) -> list[list[str]]:
    hunks: list[list[str]] = []
    for line in difflib.unified_diff(baseline, candidate, lineterm="", n=0):
        if line.startswith(("---", "+++")):
            continue
        if line.startswith("@@"):
            hunks.append([])
        else:
            hunks[-1].append(line)
    return hunks


def json_differences(baseline, candidate, path: str, args: argparse.Namespace, ignored: set[str]) -> list[str]:
    if path in ignored:
        return []
    if isinstance(baseline, dict) and isinstance(candidate, dict):
        found = []
        for key in sorted(set(baseline) | set(candidate)):
            child = f"{path}.{key}" if path else key
            if key not in candidate:
                found.append(f"-{child} (missing in candidate)")
            elif key not in baseline:
                if not args.allow_additive_keys and child not in ignored:
                    found.append(f"+{child} (only in candidate)")
            else:
                found.extend(json_differences(baseline[key], candidate[key], child, args, ignored))
        return found
    if isinstance(baseline, list) and isinstance(candidate, list):
        found = []
        if len(baseline) != len(candidate):
            found.append(f"~{path} length {len(baseline)} -> {len(candidate)}")
        for index, (left, right) in enumerate(zip(baseline, candidate)):
            found.extend(json_differences(left, right, f"{path}[{index}]", args, ignored))
        return found
    numeric = (int, float)
    if isinstance(baseline, numeric) and isinstance(candidate, numeric) and not isinstance(baseline, bool) and not isinstance(candidate, bool):
        if isinstance(baseline, int) and isinstance(candidate, int):
            same = baseline == candidate
        else:
            same = math.isclose(baseline, candidate, rel_tol=args.amount_tolerance, abs_tol=1e-12)
        return [] if same else [f"~{path} {baseline!r} -> {candidate!r}"]
    if path.startswith("outputs.") and isinstance(baseline, str) and isinstance(candidate, str):
        left, right = re.split(r"[\\/]", baseline)[-1], re.split(r"[\\/]", candidate)[-1]
        return [] if left == right else [f"~{path} {left!r} -> {right!r}"]
    return [] if baseline == candidate else [f"~{path} {baseline!r} -> {candidate!r}"]


def pptx_records(path: Path) -> list[str]:
    from pptx import Presentation

    presentation = Presentation(str(path))
    records = [f"slides={len(presentation.slides)}"]
    core = presentation.core_properties
    for field in ("title", "author", "subject", "keywords", "comments", "category"):
        records.append(f"core.{field}={getattr(core, field) or ''!r}")

    def describe(shapes, prefix: str) -> None:
        for index, shape in enumerate(shapes):
            label = f"{prefix}.shape[{index}] {shape.shape_type} {shape.name!r}"
            records.append(f"{label} @ {shape.left},{shape.top},{shape.width},{shape.height}")
            if shape.shape_type == 6 and hasattr(shape, "shapes"):
                describe(shape.shapes, f"{prefix}.shape[{index}]")
            if getattr(shape, "has_text_frame", False) and shape.has_text_frame:
                for paragraph_index, paragraph in enumerate(shape.text_frame.paragraphs):
                    runs = [(run.text, run.font.size.pt if run.font.size else None, run.font.bold) for run in paragraph.runs]
                    records.append(f"{label}.p[{paragraph_index}] {runs!r}")
            if getattr(shape, "has_table", False) and shape.has_table:
                for row_index, row in enumerate(shape.table.rows):
                    cells = [cell.text for cell in row.cells]
                    records.append(f"{label}.row[{row_index}] {cells!r}")

    for slide_index, slide in enumerate(presentation.slides, start=1):
        describe(slide.shapes, f"S{slide_index}")
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame is not None:
            records.append(f"S{slide_index}.notes {slide.notes_slide.notes_text_frame.text!r}")
    return records


def pdf_records(path: Path) -> list[str]:
    data = path.read_bytes()
    pages = max((int(value) for value in re.findall(rb"/Count\s+(\d+)", data)), default=0)
    return [f"pages={pages}", f"encrypted={b'/Encrypt' in data}"]


def approved_entries(path: Path | None) -> list[dict]:
    if not path:
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data.get("approved", []) if isinstance(data, dict) else data
    for entry in entries:
        if "file" not in entry or not ("contains" in entry or "regex" in entry) or not entry.get("reason"):
            raise ValueError("Each approved entry needs file, contains|regex and reason.")
    return entries


def is_approved(relative: str, hunk: list[str], entries: list[dict]) -> str | None:
    """A change hunk is approved when any of its lines matches an approved entry for the file."""
    for entry in entries:
        if not fnmatch.fnmatch(relative, entry["file"]):
            continue
        for line in hunk:
            if ("contains" in entry and entry["contains"] in line) or ("regex" in entry and re.search(entry["regex"], line)):
                return entry["reason"]
    return None


def main() -> int:
    args = parse_args()
    for label, root in (("baseline", args.baseline), ("candidate", args.candidate)):
        if not root.is_dir():
            print(f"compare_outputs: {label} directory not found", file=sys.stderr)
            return 2
    entries = approved_entries(args.approved)
    ignored = DEFAULT_IGNORED_KEYS | set(args.ignore_key)
    results: list[dict] = []
    compared = 0

    for relative in relative_files(args.baseline):
        candidate_path = args.candidate / relative
        baseline_path = args.baseline / relative
        if not candidate_path.is_file():
            results.append({"file": relative, "line": "missing in candidate", "approved": is_approved(relative, ["missing in candidate"], entries)})
            continue
        suffix = baseline_path.suffix.lower()
        if suffix == ".md":
            hunks = diff_hunks(text_lines(baseline_path), text_lines(candidate_path))
        elif suffix == ".json":
            changed = json_differences(json.loads(baseline_path.read_text(encoding="utf-8")), json.loads(candidate_path.read_text(encoding="utf-8")), "", args, ignored)
            hunks = [[line] for line in changed]
        elif suffix == ".pptx":
            hunks = diff_hunks(pptx_records(baseline_path), pptx_records(candidate_path))
        else:
            hunks = diff_hunks(pdf_records(baseline_path), pdf_records(candidate_path))
        compared += 1
        for hunk in hunks:
            reason = is_approved(relative, hunk, entries)
            for line in hunk:
                results.append({"file": relative, "line": line, "approved": reason})

    unapproved = [item for item in results if not item["approved"]]
    summary = {
        "status": "FAIL" if unapproved else "PASS",
        "comparedFiles": compared,
        "differences": len(results),
        "approved": len(results) - len(unapproved),
        "unapproved": len(unapproved),
        "items": results,
    }
    if args.json:
        args.json.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"compare_outputs: {summary['status']} ({compared} files, {len(results)} differences, {len(unapproved)} unapproved)")
    for item in unapproved[:40]:
        print(f"  {item['file']}: {item['line'][:220]}")
    if len(unapproved) > 40:
        print(f"  ... {len(unapproved) - 40} more")
    return 1 if unapproved else 0


if __name__ == "__main__":
    raise SystemExit(main())
