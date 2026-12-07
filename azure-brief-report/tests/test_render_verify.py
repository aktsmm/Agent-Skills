"""Tests for insights, Markdown rendering and the verification gate (no PowerPoint needed)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from briefkit import strings_ja as S
from briefkit.config import Config
from briefkit.markdown_out import render_markdown
from briefkit.model import build_insights, run_rate_assessment, short_label
from briefkit.paths import artifact_names
from briefkit.pptx_out import build_presentation
from briefkit.rules import load_ruleset
from briefkit.summarize import build_summary
from briefkit.verify import verify
from synthetic import make_config, write_pdf, write_report_manifest, write_run

AS_OF = date(2026, 12, 8)
DATA_AS_OF = date(2026, 12, 7)


def prepare(tmp_path: Path, keys: tuple[str, ...] = ("prod", "eval"), **config_overrides) -> tuple[Config, dict, Path]:
    config = make_config(keys, **config_overrides)
    run_dir = write_run(tmp_path / "run", config)
    summary = build_summary(run_dir, config)
    (run_dir / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    return config, summary, run_dir


def insights_for(config: Config, summary: dict):
    return build_insights(summary, config, DATA_AS_OF, load_ruleset(config))


def test_threshold_boundary_is_flat_and_beyond_is_a_change() -> None:
    assert run_rate_assessment(105.0, 100.0, 5.0) == S.FLAT_ASSESSMENT
    assert run_rate_assessment(95.0, 100.0, 5.0) == S.FLAT_ASSESSMENT
    assert run_rate_assessment(105.1, 100.0, 5.0) == S.changed_assessment(True)
    assert run_rate_assessment(94.9, 100.0, 5.0) == S.changed_assessment(False)
    assert run_rate_assessment(10.0, 0.0, 5.0) == S.NO_COMPARISON


def test_trend_labels_cover_new_flat_up_and_down() -> None:
    assert S.trend_label(10, 0, 5) == "新規" and S.trend_label(0, 0, 5) == "-"
    assert S.trend_label(100, 100, 5).startswith("→")
    assert S.trend_label(150, 100, 5).startswith("▲") and "増" in S.trend_label(150, 100, 5)
    assert S.trend_label(50, 100, 5).startswith("▼") and "減" in S.trend_label(50, 100, 5)
    assert S.trend_label(0, 100, 5).startswith("▼")


def test_short_label_drops_the_trailing_marker_only_when_present() -> None:
    assert short_label("本番系") == "本番" and short_label("Production") == "Production"


def test_insights_run_rate_uses_the_data_date(tmp_path: Path) -> None:
    config, summary, _ = prepare(tmp_path)
    insights = insights_for(config, summary)
    first = insights.envs[0].key
    assert insights.latest_month == "2026/12" and insights.previous_month == "2026/11"
    assert insights.days_in_month == 31
    assert insights.projection[first] == pytest.approx(insights.latest[first] / 7 * 31)


def test_markdown_lists_both_environments_and_the_change_notes(tmp_path: Path) -> None:
    config, summary, _ = prepare(tmp_path)
    insights = insights_for(config, summary)
    plain = render_markdown(config, insights, AS_OF, None)
    assert "Env 1" in plain and "Env 2" in plain and "2026-12-07" in plain and "通貨: JPY" in plain
    notes = {"title": "Note title", "evidence": ["e1"], "confirmations": ["c1"], "caveat": "caveat text"}
    with_notes = render_markdown(config, insights, AS_OF, notes)
    assert "### Note title" in with_notes and "caveat text" in with_notes and "### Note title" not in plain


@pytest.mark.parametrize("keys, has_total", [(("only",), False), (("a", "b"), True), (("a", "b", "c"), True), (tuple(f"e{i}" for i in range(8)), True)])
def test_markdown_tables_follow_the_environment_count(tmp_path: Path, keys: tuple[str, ...], has_total: bool) -> None:
    config, summary, _ = prepare(tmp_path, keys)
    markdown = render_markdown(config, insights_for(config, summary), AS_OF, None)
    header = next(line for line in markdown.splitlines() if line.startswith("| 月 |"))
    assert header.count("|") == len(keys) + (1 if has_total else 0) + 2
    assert ("合計" in header) is has_total
    assert all(f"| {environment.label} |" in markdown for environment in config.environments)
    assert markdown.count("### Env") == len(keys)


def make_deliverables(tmp_path: Path, config: Config, summary: dict, run_dir: Path, *, markdown_extra: str = "", pdf_pages: int | None = None, encrypted: bool = False) -> Path:
    names = artifact_names(config, AS_OF)
    deliverables = tmp_path / "out"
    deliverables.mkdir()
    insights = insights_for(config, summary)
    (deliverables / names["markdown"]).write_text(render_markdown(config, insights, AS_OF, None) + markdown_extra, encoding="utf-8")
    count, notes = build_presentation(config, insights, AS_OF, None, deliverables / names["powerpoint"])
    pages = count if pdf_pages is None else pdf_pages
    write_pdf(deliverables / names["pdf"], pages, encrypted_marker=encrypted)
    (deliverables / names["speaker_notes"]).write_text(json.dumps({"slides": [{"index": i, "text": t} for i, t in enumerate(notes, 1)]}), encoding="utf-8")
    write_report_manifest(deliverables / names["report_manifest"], run_dir, config, deliverables / names["powerpoint"], count, pages, encrypted, deliverables / names["pdf"])
    return deliverables


def test_verify_passes_for_consistent_deliverables(tmp_path: Path) -> None:
    config, summary, run_dir = prepare(tmp_path)
    result = verify(config, AS_OF, run_dir, make_deliverables(tmp_path, config, summary, run_dir))
    assert result["status"] == "PASS", [item for item in result["checks"] if not item["pass"]]


@pytest.mark.parametrize(
    "scenario, failing_check, kwargs",
    [
        ("internal command", "customer-safe", {"markdown_extra": "\nrun az login first\n"}),
        ("user path", "customer-safe", {"markdown_extra": "\nC:" + "\\Users\\someone\\x\n"}),
        ("page count mismatch", "pdf-page-count", {"pdf_pages": 3}),
        ("encrypted pdf", "pdf-unencrypted", {"encrypted": True}),
    ],
)
def test_verify_fails_for_tampered_deliverables(tmp_path: Path, scenario: str, failing_check: str, kwargs: dict) -> None:
    config, summary, run_dir = prepare(tmp_path)
    result = verify(config, AS_OF, run_dir, make_deliverables(tmp_path, config, summary, run_dir, **kwargs))
    assert result["status"] == "FAIL"
    assert failing_check in [item["name"] for item in result["checks"] if not item["pass"]], scenario


def test_verify_rejects_customer_specific_forbidden_terms_without_echoing_them(tmp_path: Path) -> None:
    config, summary, run_dir = prepare(tmp_path, customerSafe={"forbiddenTerms": ["ZZ-Internal-Marker"]})
    deliverables = make_deliverables(tmp_path, config, summary, run_dir, markdown_extra="\nZZ-Internal-Marker\n")
    result = verify(config, AS_OF, run_dir, deliverables)
    assert "customer-safe" in [item["name"] for item in result["checks"] if not item["pass"]]
    assert "ZZ-Internal-Marker" not in json.dumps(result) and "ZZ-Internal-Marker" not in (deliverables / "validation" / "verify-brief-report.json").read_text(encoding="utf-8")
