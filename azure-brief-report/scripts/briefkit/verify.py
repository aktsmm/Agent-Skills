"""Distribution gate for generated report deliverables.

Modes: full (PDF required; PASS can be distributed), no-pdf (PDF checks skipped; PARTIAL, never
distributable) and replay (historical runs without per-environment provenance; REPLAY_PASS,
never distributable).
"""

from __future__ import annotations

import json
import re
import zipfile
from datetime import date
from pathlib import Path

from .arm import ADVISOR_CATEGORIES
from .config import Config
from .dates import data_as_of
from .forbidden_patterns import GUID_PATTERN, find_deliverable_hits
from .paths import RAW_SUBDIRECTORY, SUMMARY_CATEGORY_NAMES, artifact_names, raw_advisor_name, raw_cost_name
from .publish import sha256_file
from .summarize import advisor_category_validated, input_digests

MODES = ("full", "no-pdf", "replay")


def load_json(path: Path):
    with Path(path).open(encoding="utf-8") as stream:
        return json.load(stream)


def check(name: str, passed: bool, actual, expected, note: str = "") -> dict:
    item = {"name": name, "pass": passed, "actual": actual, "expected": expected}
    if note:
        item["note"] = note
    return item


def inspect_pdf(pdf_path: Path) -> dict | None:
    """Text, metadata and page count read with PyMuPDF; None when the PDF cannot be inspected."""
    try:
        import fitz  # PyMuPDF
    except ImportError:
        return None
    try:
        with fitz.open(str(pdf_path)) as document:
            text = "\n".join(page.get_text() for page in document)
            metadata = " ".join(str(value) for value in (document.metadata or {}).values() if value)
            return {"text": text + "\n" + metadata, "pages": document.page_count, "encrypted": bool(document.is_encrypted)}
    except Exception:
        return None


def verify(config: Config, as_of: date, run_dir: Path, deliverables_dir: Path, mode: str = "full") -> dict:
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    names = artifact_names(config, as_of)
    run_dir = Path(run_dir)
    deliverables = Path(deliverables_dir)
    manifest = load_json(run_dir / names["manifest"])
    summary = load_json(run_dir / names["summary"])
    report = load_json(deliverables / names["report_manifest"])
    notes = load_json(deliverables / names["speaker_notes"])
    markdown = (deliverables / names["markdown"]).read_text(encoding="utf-8")
    pptx_path = deliverables / names["powerpoint"]
    pdf_path = deliverables / names["pdf"]
    keys = [environment.key for environment in config.environments]
    env_summaries = {key: summary.get("environments", {}).get(key, {}) for key in keys}
    replay = mode == "replay"
    with_pdf = mode != "no-pdf"

    expected_raw = {raw_cost_name(key) for key in keys}
    expected_raw.update(raw_advisor_name(key, category) for key in keys for category in ADVISOR_CATEGORIES)
    actual_raw = {path.name for path in (run_dir / RAW_SUBDIRECTORY).glob("*.json")}
    environment_statuses = {key: manifest.get("environments", {}).get(key, {}).get("status") for key in keys}
    currencies = sorted({currency for key in keys for currency in env_summaries[key].get("cost", {}).get("currency", [])})

    with zipfile.ZipFile(pptx_path) as archive:
        slide_count = len([name for name in archive.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", name)])
        note_count = len([name for name in archive.namelist() if re.fullmatch(r"ppt/notesSlides/notesSlide\d+\.xml", name)])
        pptx_text = " ".join(archive.read(name).decode("utf-8", errors="ignore") for name in archive.namelist() if name.endswith(".xml"))

    expected_slides = report["slideCount"]
    provenance = sorted({env_summaries[key].get("provenance", "legacy") for key in keys})
    recorded = provenance == ["recorded"]
    expected_date = manifest["dataAsOf"]
    collected_dates = {key: data_as_of(env_summaries[key]["collectedAtUtc"], config).isoformat() for key in keys if recorded}
    windows = {key: json.dumps(env_summaries[key].get("window"), sort_keys=True) for key in keys}

    combined_text = markdown + "\n" + pptx_text
    identifiers = [value for environment in config.environments for value in (environment.tenant_id, environment.subscription_id)]
    pdf_bytes = pdf_path.read_bytes() if with_pdf else b""
    pdf_info = inspect_pdf(pdf_path) if with_pdf else None
    pdf_scan = "skipped" if not with_pdf else ("text+metadata" if pdf_info else "failed")
    if with_pdf:
        combined_text += "\n" + (pdf_info["text"] if pdf_info else "") + "\n" + pdf_bytes.decode("latin-1")
    forbidden_hits = sorted(set(find_deliverable_hits(combined_text)))
    lowered_text = combined_text.lower()
    forbidden_hits += [f"forbiddenTerms[{index}]" for index, term in enumerate(config.forbidden_terms) if term.lower() in lowered_text]
    identifier_hits = [value for value in identifiers if value.lower() in combined_text.lower()]
    stray_guids = [guid for guid in GUID_PATTERN.findall(markdown) if guid.lower() in {i.lower() for i in identifiers}]

    current_inputs = input_digests(run_dir, config)
    summary_inputs = summary.get("inputs") or {}
    summary_bound = {key: summary_inputs.get(key) for key in ("manifestSha256", "raw")} == {key: current_inputs[key] for key in ("manifestSha256", "raw")}
    report_inputs = report.get("inputs") or {}
    summary_file = run_dir / names["summary"]
    report_bound = report_inputs == {**current_inputs, "summarySha256": sha256_file(summary_file)}
    category_dates = {}
    if recorded:
        for key in keys:
            stamps = env_summaries[key].get("categoryCollectedAtUtc") or {}
            expected_categories = {"cost", *ADVISOR_CATEGORIES}
            category_dates[key] = "missing" if set(stamps) != expected_categories else sorted({data_as_of(value, config).isoformat() for value in stamps.values()})
    category_dates_ok = all(value == [expected_date] for value in category_dates.values())
    identity_ok = replay and not recorded or all(env_summaries[key].get("identitySha256") == environment.identity_digest for key, environment in zip(keys, config.environments))
    unverified_zeros: list[str] = []
    if not replay:
        manifest_envs = manifest.get("environments") or {}
        raw_root = run_dir / RAW_SUBDIRECTORY
        for key in keys:
            manifest_env = manifest_envs.get(key) if isinstance(manifest_envs, dict) else None
            env_advisor = (env_summaries.get(key) or {}).get("advisor")
            for category in ADVISOR_CATEGORIES:
                summary_cat = SUMMARY_CATEGORY_NAMES.get(category, category)
                raw_path = raw_root / raw_advisor_name(key, category)
                raw_count: int | None = None
                if raw_path.exists():
                    try:
                        raw_payload = load_json(raw_path)
                        if isinstance(raw_payload, list):
                            raw_count = len(raw_payload)
                        elif isinstance(raw_payload, dict) and isinstance(raw_payload.get("value"), list):
                            raw_count = len(raw_payload["value"])
                    except Exception:
                        raw_count = None
                cat_entry = env_advisor.get(summary_cat) if isinstance(env_advisor, dict) else None
                summary_total = cat_entry.get("total") if isinstance(cat_entry, dict) else None
                if raw_count is None or not isinstance(summary_total, int) or isinstance(summary_total, bool):
                    unverified_zeros.append(f"{key}:{summary_cat}(malformed)")
                elif raw_count != summary_total:
                    unverified_zeros.append(f"{key}:{summary_cat}(count-mismatch)")
                elif raw_count == 0 and not advisor_category_validated(manifest_env or {}, summary_cat):
                    unverified_zeros.append(f"{key}:{summary_cat}")

    advisor_zero_note = ""
    if not replay and unverified_zeros:
        parts = []
        if any("(count-mismatch)" in item or "(malformed)" in item for item in unverified_zeros):
            parts.append("Raw/summary Advisor count mismatch or malformed data: re-run analyze_azure_usage.py and build_report.py (or recollect if raw is corrupt).")
        if any(not item.endswith(")") for item in unverified_zeros):
            parts.append("An empty Advisor category lacks strict collection proof (advisorPages): recollect the affected environment (same day) or the full run before distribution.")
        advisor_zero_note = " ".join(parts)

    checks = [
        check("environment-status", all(value == "succeeded" for value in environment_statuses.values()), environment_statuses, {key: "succeeded" for key in keys}),
        check("raw-files", expected_raw <= actual_raw, sorted(actual_raw), sorted(expected_raw), "" if expected_raw <= actual_raw else "A raw file is missing: collect the affected environment again."),
        check("summary-matches-raw", summary_bound, summary_bound, True, "" if summary_bound else "Raw data or the manifest changed after analysis: run analyze_azure_usage.py again."),
        check("report-matches-inputs", report_bound, report_bound, True, "" if report_bound else "The report was built from different inputs than the current ones: run analyze and build again."),
        check("provenance", recorded or replay, provenance, ["recorded"], "" if recorded else "Legacy runs without per-environment provenance can only be verified with --replay."),
        check("environment-identity", identity_ok, identity_ok, True, "" if identity_ok else "The tenant or subscription in the config differs from the one the data was collected from."),
        check("collected-date-consistency", True if replay and not recorded else set(collected_dates.values()) <= {expected_date}, "unknown (legacy)" if not recorded else collected_dates, expected_date),
        check("category-date-consistency", True if replay and not recorded else category_dates_ok, "unknown (legacy)" if not recorded else category_dates, [expected_date], "Every cost and Advisor category must be collected on the data-as-of date."),
        check("advisor-zero-verified", True if replay else not unverified_zeros, "skipped (replay)" if replay else unverified_zeros, [], advisor_zero_note),
        check("window-consistency", True if replay and not recorded else len(set(windows.values())) == 1, "unknown (legacy)" if not recorded else windows, "one identical window"),
        check("currency-single", len(currencies) == 1, currencies, "exactly one currency"),
        check("markdown-data-date", expected_date in markdown, expected_date in markdown, True),
        check("markdown-currency", bool(currencies) and f"通貨: {currencies[0]}" in markdown, bool(currencies) and f"通貨: {currencies[0]}" in markdown, True),
        check("pptx-slide-count", slide_count == expected_slides, slide_count, expected_slides),
        check("speaker-notes", note_count == expected_slides == len(notes["slides"]), {"pptx": note_count, "manifest": len(notes["slides"])}, expected_slides),
    ]
    if with_pdf:
        pdf_pages = pdf_info["pages"] if pdf_info else None
        recorded_hash = str(report["pdf"].get("canonicalPptxSha256", "")).lower()
        recorded_pdf_hash = str(report["pdf"].get("pdfSha256", "")).lower()
        pairing = bool(recorded_hash) and sha256_file(pptx_path).lower() == recorded_hash and bool(recorded_pdf_hash) and sha256_file(pdf_path).lower() == recorded_pdf_hash
        checks += [
            check("pdf-inspected", pdf_info is not None, pdf_scan, "text+metadata", "" if pdf_info else "PyMuPDF (pip install pymupdf) is required and the PDF must be parseable; the PDF cannot be cleared without text inspection."),
            check("pdf-page-count", pdf_pages == expected_slides == report["pdf"]["pageCount"], pdf_pages, expected_slides),
            check("pdf-unencrypted", b"/Encrypt" not in pdf_bytes and not report["pdf"]["encrypted"] and not (pdf_info or {}).get("encrypted", False), b"/Encrypt" in pdf_bytes, False),
            check("pptx-hash-unchanged-on-export", report["pdf"].get("canonicalHashUnchanged") is True, report["pdf"].get("canonicalHashUnchanged"), True),
            check("pdf-paired-with-pptx", pairing, "match" if pairing else "mismatch", "match", "The PDF and PPTX must be the files recorded at export time."),
        ]
    checks += [
        check("customer-safe", not forbidden_hits, forbidden_hits, []),
        check("no-identifiers", not identifier_hits and not stray_guids, [value[:8] + "..." for value in identifier_hits], [], f"pdf scan: {pdf_scan}"),
    ]

    failed = not all(item["pass"] for item in checks)
    status = "FAIL" if failed else {"full": "PASS", "no-pdf": "PARTIAL", "replay": "REPLAY_PASS"}[mode]
    result = {"status": status, "mode": mode, "checks": checks}
    output = deliverables / "validation" / "verify-brief-report.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result
