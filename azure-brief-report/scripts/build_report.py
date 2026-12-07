"""Build the customer-safe Markdown, PowerPoint and PDF report from summary.json.

All outputs are generated in a local staging directory, verified there, and only then published
into the run directory in one all-or-nothing step. Requires PowerPoint (COM) for the PDF.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from briefkit import pdf_export  # noqa: E402
from briefkit.change_notes import ChangeNotesError, load_change_notes  # noqa: E402
from briefkit.config import ConfigError, load_config  # noqa: E402
from briefkit.markdown_out import render_markdown  # noqa: E402
from briefkit.model import DataError, build_insights  # noqa: E402
from briefkit.paths import artifact_names, resolve_config_path, resolve_run_dir, resolve_workspace  # noqa: E402
from briefkit.pptx_out import DEFAULT_TEMPLATE, build_presentation, check_template_readable  # noqa: E402
from briefkit.publish import PublishError, publish, sha256_file  # noqa: E402
from briefkit.rules import load_ruleset  # noqa: E402
from briefkit.summarize import input_digests  # noqa: E402
from briefkit.verify import verify  # noqa: E402

DEFAULT_DISTRIBUTION = {"powerPoint": "Internal presentation only", "pdf": "Customer distribution"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", help="Workspace root (default: current directory).")
    parser.add_argument("--config", help="Config file (default: <workspace>/brief-report.config.json).")
    parser.add_argument("--as-of", type=date.fromisoformat, required=True)
    parser.add_argument("--run-dir", help="Run directory with raw data, manifest and summary (default: from the config).")
    parser.add_argument("--out-dir", help="Staging directory (default: a new local temporary directory).")
    parser.add_argument("--template", help="PowerPoint template (default: the skill template).")
    parser.add_argument("--no-publish", action="store_true", help="Generate and verify in the staging directory only.")
    parser.add_argument("--replay", action="store_true", help="Rebuild a historical run without per-environment provenance (REPLAY_PASS; not distributable).")
    return parser.parse_args()


def save_json(path: Path, value: dict) -> None:
    with path.open("w", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)


def main() -> int:
    args = parse_args()
    try:
        workspace = resolve_workspace(args.workspace)
        config = load_config(resolve_config_path(workspace, args.config))
    except (ConfigError, FileNotFoundError) as error:
        print(f"build_report: {error}", file=sys.stderr)
        return 2

    as_of = args.as_of
    names = artifact_names(config, as_of)
    run_dir = Path(args.run_dir).resolve() if args.run_dir else resolve_run_dir(config, workspace, as_of)
    summary_path = run_dir / names["summary"]
    if not summary_path.exists():
        print(f"build_report: Summary is missing: {summary_path}", file=sys.stderr)
        return 2
    summary_bytes = summary_path.read_bytes()
    # Digests are taken before any input is used, so a change made during the build fails verification.
    inputs = {**input_digests(run_dir, config), "summarySha256": hashlib.sha256(summary_bytes).hexdigest()}
    summary = json.loads(summary_bytes.decode("utf-8"))
    if summary.get("asOf") != as_of.isoformat():
        print("build_report: Summary as-of date does not match the requested report date.", file=sys.stderr)
        return 2
    data_as_of = date.fromisoformat(summary.get("dataAsOf", summary["asOf"]))

    template = Path(args.template).resolve() if args.template else DEFAULT_TEMPLATE
    try:
        check_template_readable(template)
        insights = build_insights(summary, config, data_as_of, load_ruleset(config, workspace))
        change_notes = load_change_notes(run_dir, config.forbidden_terms)
    except (ConfigError, DataError, ChangeNotesError, ValueError, FileNotFoundError) as error:
        print(f"build_report: {error}", file=sys.stderr)
        return 2

    # Nothing is written until every input has been validated.
    staging = Path(args.out_dir).resolve() if args.out_dir else Path(tempfile.mkdtemp(prefix="azure-brief-"))
    staging.mkdir(parents=True, exist_ok=True)
    markdown_path = staging / names["markdown"]
    pptx_path = staging / names["powerpoint"]
    pdf_path = staging / names["pdf"]
    notes_path = staging / names["speaker_notes"]

    markdown_path.write_text(render_markdown(config, insights, as_of, change_notes), encoding="utf-8")
    slide_count, speaker_notes = build_presentation(config, insights, as_of, change_notes, pptx_path, template)
    save_json(notes_path, {
        "schemaVersion": 1,
        "asOf": as_of.isoformat(),
        "dataAsOf": data_as_of.isoformat(),
        "slides": [{"index": index, "text": text} for index, text in enumerate(speaker_notes, start=1)],
    })

    pdf_validation = pdf_export.export_pdf(pptx_path, pdf_path, config.require_unencrypted_pdf)
    pdf_validation["pageCount"] = pdf_export.pdf_page_count(pdf_path)
    pdf_validation["pdfSha256"] = sha256_file(pdf_path)
    if pdf_validation["pageCount"] != slide_count:
        raise RuntimeError(f"PDF page count {pdf_validation['pageCount']} does not match slide count {slide_count}.")

    def relative(path: Path) -> str:
        try:
            return str((run_dir / path.name).relative_to(workspace))
        except ValueError:
            return str(run_dir / path.name)

    save_json(staging / names["report_manifest"], {
        "schemaVersion": 1,
        "asOf": as_of.isoformat(),
        "dataAsOf": data_as_of.isoformat(),
        "generatedAtUtc": datetime.now(timezone.utc).isoformat(),
        "outputs": {
            "markdown": relative(markdown_path),
            "powerPoint": relative(pptx_path),
            "pdf": relative(pdf_path),
            "speakerNotes": relative(notes_path),
        },
        "distribution": config.distribution or DEFAULT_DISTRIBUTION,
        "slideCount": slide_count,
        "inputs": inputs,
        "pdf": pdf_validation,
    })

    result = verify(config, as_of, run_dir, staging, "replay" if args.replay else "full")
    print(f"Staging: {staging}")
    print(f"Verification: {result['status']}")
    if result["status"] not in ("PASS", "REPLAY_PASS"):
        for item in result["checks"]:
            if not item["pass"]:
                print(f"  FAIL {item['name']}: actual={item['actual']} expected={item['expected']}")
        print("Nothing was published. Fix the failed checks and rebuild.")
        return 1
    if args.no_publish:
        print("Generated and verified in staging only (--no-publish).")
        return 0

    pdf_export.close_open_presentation(run_dir / names["powerpoint"])
    files = {
        markdown_path: run_dir / names["markdown"],
        pptx_path: run_dir / names["powerpoint"],
        pdf_path: run_dir / names["pdf"],
        notes_path: run_dir / names["speaker_notes"],
        staging / names["report_manifest"]: run_dir / names["report_manifest"],
        staging / "validation" / "verify-brief-report.json": run_dir / "validation" / "verify-brief-report.json",
    }
    try:
        publish(files, run_dir)
    except PublishError as error:
        print(f"build_report: {error}", file=sys.stderr)
        return 1
    if not args.out_dir:
        shutil.rmtree(staging, ignore_errors=True)
    print(f"Markdown: {run_dir / names['markdown']}")
    print(f"PowerPoint: {run_dir / names['powerpoint']}")
    print(f"PDF: {run_dir / names['pdf']}")
    print(f"Slides: {slide_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
