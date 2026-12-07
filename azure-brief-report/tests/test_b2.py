"""Tests for stage B2: currency, month coverage, windows, collection provenance, verification modes."""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from briefkit import access, arm, collect
from briefkit.access import action_allowed
from briefkit.markdown_out import render_markdown
from briefkit.model import DataError, build_insights, covered_months, derive_currency
from briefkit.money import format_amount
from briefkit.paths import artifact_names, raw_cost_name
from briefkit.pptx_out import build_presentation
from briefkit.rules import load_ruleset
from briefkit.summarize import build_summary
from briefkit.verify import verify
from synthetic import DEFAULT_MONTHS, DEFAULT_SERVICES, make_config, write_pdf, write_report_manifest, write_run

AS_OF = date(2026, 12, 8)
DATA_AS_OF = date(2026, 12, 7)
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def summary_for(tmp_path: Path, keys=("prod", "eval"), **kwargs):
    config = make_config(keys)
    run_dir = write_run(tmp_path / "run", config, **kwargs)
    summary = build_summary(run_dir, config)
    (run_dir / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    return config, summary, run_dir


def insights(config, summary, data_as_of=DATA_AS_OF):
    return build_insights(summary, config, data_as_of, load_ruleset(config))


# --- currency and money -------------------------------------------------------------------------

@pytest.mark.parametrize(
    "value, currency, expected",
    [(1234567.4, "JPY", "¥1,234,567"), (2.5, "JPY", "¥2"), (3.5, "JPY", "¥4"), (1234.5, "USD", "$1,234.50"), (0.125, "USD", "$0.12"), (99.0, "CHF", "CHF 99.00"), (-5.0, "JPY", "¥-5"), (1e9, "EUR", "€1,000,000,000.00")],
)
def test_amounts_use_currency_specific_digits(value: float, currency: str, expected: str) -> None:
    assert format_amount(value, currency) == expected


def test_currency_is_derived_from_the_data_and_must_be_single(tmp_path: Path) -> None:
    config, summary, _ = summary_for(tmp_path, currency="USD")
    assert insights(config, summary).currency == "USD"
    assert insights(config, summary).fmt(1234.5) == "$1,234.50"
    summary["environments"]["eval"]["cost"]["currency"] = ["JPY"]
    with pytest.raises(DataError):
        derive_currency(list(summary["environments"].values()))


def test_an_empty_environment_borrows_the_currency_of_the_others_and_all_empty_is_an_error() -> None:
    populated = {"cost": {"currency": ["EUR"]}}
    empty = {"cost": {"currency": []}}
    assert derive_currency([populated, empty]) == "EUR"
    with pytest.raises(DataError):
        derive_currency([empty, empty])


def test_reports_show_the_derived_currency(tmp_path: Path) -> None:
    config, summary, _ = summary_for(tmp_path, currency="USD")
    markdown = render_markdown(config, insights(config, summary), AS_OF, None)
    assert "通貨: USD" in markdown and "$" in markdown and "¥" not in markdown


# --- months, coverage and early month ------------------------------------------------------------

def test_covered_months_follow_the_window_including_year_boundaries() -> None:
    assert covered_months({"from": "2026-11-01", "toExclusive": "2027-02-01"}) == {"2026/11", "2026/12", "2027/01"}
    assert covered_months({"from": "2026-12-01", "toExclusive": "2026-12-09"}) == {"2026/12"}


def test_a_month_without_rows_is_zero_only_when_the_window_covered_it(tmp_path: Path) -> None:
    months = DEFAULT_MONTHS
    services = {"A": [1.0, 2.0, 0.0, 4.0, 5.0, 6.0, 7.0]}
    config, summary, _ = summary_for(tmp_path, services=services)
    # drop 2026-08 rows entirely: the window still covers it, so it is a valid zero
    for item in summary["environments"].values():
        item["cost"]["monthlyTotal"].pop("2026/08", None)
    built = insights(config, summary)
    assert dict(built.envs[0].months)["2026/08"] == 0.0 and built.months == tuple(m.replace("-", "/") for m in months)


def test_an_environment_whose_window_misses_a_month_is_an_error(tmp_path: Path) -> None:
    config, summary, _ = summary_for(tmp_path)
    eval_summary = summary["environments"]["eval"]
    eval_summary["window"] = {"from": "2026-10-01", "toExclusive": "2026-12-09"}
    for month in ("2026/06", "2026/07", "2026/08", "2026/09"):
        eval_summary["cost"]["monthlyTotal"].pop(month)
    with pytest.raises(DataError):
        insights(config, summary)


def test_missing_current_month_is_not_replaced_by_zero(tmp_path: Path) -> None:
    config, summary, _ = summary_for(tmp_path)
    for item in summary["environments"].values():
        item["cost"]["monthlyTotal"].pop("2026/12")
    with pytest.raises(DataError):
        insights(config, summary)


def test_missing_previous_month_inside_the_window_is_a_valid_zero(tmp_path: Path) -> None:
    config, summary, _ = summary_for(tmp_path)
    for item in summary["environments"].values():
        item["cost"]["monthlyTotal"].pop("2026/11")
    built = insights(config, summary)
    assert built.previous["prod"] == 0.0 and built.assessment["prod"].startswith("比較対象なし")


def test_early_month_adds_a_reference_note_to_the_reports(tmp_path: Path) -> None:
    config, summary, _ = summary_for(tmp_path)
    built = insights(config, summary, date(2026, 12, 2))
    assert built.early_month
    assert "経過日数が2日と少ない" in render_markdown(config, built, AS_OF, None)
    assert "経過日数" not in render_markdown(config, insights(config, summary), AS_OF, None).split("## 変化インサイト")[0]


# --- window limit --------------------------------------------------------------------------------

@pytest.mark.parametrize("start, end, ok", [
    (date(2026, 1, 1), date(2026, 12, 31), True),   # 364 days
    (date(2026, 1, 1), date(2027, 1, 1), False),    # 365 days
    (date(2026, 1, 1), date(2027, 1, 2), False),    # 366 days
    (date(2024, 3, 1), date(2025, 2, 28), True),    # leap-year window of 364 days
    (date(2024, 2, 1), date(2025, 1, 31), False),   # 365 days across a leap day
])
def test_window_limit_is_enforced_on_the_dates_actually_sent(start: date, end: date, ok: bool) -> None:
    if ok:
        arm.validate_window(start, end)
    else:
        with pytest.raises(arm.ArmError):
            arm.validate_window(start, end)


# --- collection ----------------------------------------------------------------------------------

def cost_page(rows: list, next_link: str | None = None) -> dict:
    properties = {"columns": [{"name": "Cost"}], "rows": rows}
    if next_link:
        properties["nextLink"] = next_link
    return {"properties": properties}


def test_cost_paging_merges_pages_and_refuses_partial_data(monkeypatch: pytest.MonkeyPatch) -> None:
    pages = [cost_page([[1]], "https://example.invalid/p2"), cost_page([[2]], "https://example.invalid/p3"), cost_page([[3]])]
    monkeypatch.setattr(arm, "arm_request", lambda method, url, token, body=None: pages.pop(0))
    payload, count = collect.collect_cost_pages("https://example.invalid/p1", "t", {"body": 1})
    assert count == 3 and payload["properties"]["rows"] == [[1], [2], [3]] and "nextLink" not in payload["properties"]
    endless = lambda method, url, token, body=None: cost_page([[0]], "https://example.invalid/next")
    monkeypatch.setattr(arm, "arm_request", endless)
    with pytest.raises(arm.ArmError):
        collect.collect_cost_pages("https://example.invalid/p1", "t", {})


def test_collect_environment_records_window_time_and_page_count(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = make_config(("prod",))
    monkeypatch.setattr(arm, "get_arm_token", lambda cli, tenant: "token")
    monkeypatch.setattr(arm, "arm_request", lambda method, url, token, body=None: cost_page([[1]]) if "CostManagement" in url else {"value": []})
    entry = collect.collect_environment("az", config.environments[0], date(2026, 6, 1), date(2026, 12, 9), tmp_path, "cost.json", lambda category: f"{category}.json")
    assert entry["provenance"] == "recorded" and entry["costPages"] == 1
    assert entry["window"] == {"from": "2026-06-01", "toExclusive": "2026-12-09"} and entry["collectedAtUtc"]
    with pytest.raises(arm.ArmError):
        collect.collect_environment("az", config.environments[0], date(2025, 1, 1), date(2026, 12, 9), tmp_path, "c.json", lambda c: "x.json")


def test_supersede_archives_instead_of_deleting(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    (run_dir / "raw").mkdir(parents=True)
    (run_dir / "manifest.json").write_text("{}", encoding="utf-8")
    (run_dir / "raw" / "cost-prod-monthly.json").write_text("{}", encoding="utf-8")
    target = collect.supersede_run(run_dir)
    assert target is not None and (target / "manifest.json").exists() and (target / "raw" / "cost-prod-monthly.json").exists()
    assert not (run_dir / "manifest.json").exists()
    assert collect.supersede_run(tmp_path / "missing") is None


def test_partial_recollection_archives_only_that_environments_raw_files(tmp_path: Path) -> None:
    raw = tmp_path / "run" / "raw"
    raw.mkdir(parents=True)
    for name in ("cost-prod-monthly.json", "advisor-prod-cost.json", "cost-eval-monthly.json", "cost-prod-eval-monthly.json", "advisor-prod-eval-cost.json"):
        (raw / name).write_text("{}", encoding="utf-8")
    moved = collect.archive_environment_raw(raw, "prod")
    assert sorted(path.name for path in moved) == ["advisor-prod-cost.json", "cost-prod-monthly.json"]
    assert (raw / "cost-eval-monthly.json").exists() and not (raw / "cost-prod-monthly.json").exists()
    assert (raw / "cost-prod-eval-monthly.json").exists() and (raw / "advisor-prod-eval-cost.json").exists()


def run_script(name: str, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCRIPTS / name), *arguments], capture_output=True, text=True, encoding="utf-8")


def test_collect_cli_refuses_to_overwrite_and_requires_an_existing_run_for_partial(tmp_path: Path) -> None:
    config = make_config(("prod",))
    (tmp_path / "brief-report.config.json").write_text(json.dumps(config.raw), encoding="utf-8")
    dry = run_script("collect_azure_usage.py", "--workspace", str(tmp_path), "--as-of", "2026-12-08")
    assert dry.returncode == 0 and "Dry run only" in dry.stdout and "Collection date" in dry.stdout
    partial = run_script("collect_azure_usage.py", "--workspace", str(tmp_path), "--as-of", "2026-12-08", "--collect", "--environment", "prod")
    assert partial.returncode == 2 and "existing run" in partial.stderr
    write_run(tmp_path / "runs" / "20261208", config)
    again = run_script("collect_azure_usage.py", "--workspace", str(tmp_path), "--as-of", "2026-12-08", "--collect")
    assert again.returncode == 2 and "--supersede" in again.stderr
    unknown = run_script("collect_azure_usage.py", "--workspace", str(tmp_path), "--as-of", "2026-12-08", "--environment", "nope")
    assert unknown.returncode == 2


# --- access check --------------------------------------------------------------------------------

def test_action_allowed_handles_wildcards_and_not_actions() -> None:
    assert action_allowed([{"actions": ["*/read"], "notActions": []}], "Microsoft.Advisor/recommendations/read")
    assert not action_allowed([{"actions": ["*/read"], "notActions": ["Microsoft.Advisor/*"]}], "Microsoft.Advisor/recommendations/read")
    assert not action_allowed([{"actions": ["Microsoft.Compute/*"], "notActions": []}], "microsoft.costmanagement/query/read")
    assert action_allowed([{"actions": ["MICROSOFT.COSTMANAGEMENT/QUERY/READ"], "notActions": []}], "Microsoft.CostManagement/query/read")


def test_check_environment_reports_ok_missing_and_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    environment = make_config(("prod",)).environments[0]
    monkeypatch.setattr(arm, "get_arm_token", lambda cli, tenant: "t")
    monkeypatch.setattr(access, "effective_permissions", lambda env, token: [{"actions": ["*/read"], "notActions": []}])
    assert access.check_environment("az", environment)["status"] == "ok"
    monkeypatch.setattr(access, "effective_permissions", lambda env, token: [{"actions": ["Microsoft.Compute/*/read"], "notActions": []}])
    missing = access.check_environment("az", environment)
    assert missing["status"] == "missing-permission" and len(missing["missing"]) == 2
    monkeypatch.setattr(arm, "get_arm_token", lambda cli, tenant: (_ for _ in ()).throw(arm.ArmError("sign in")))
    assert access.check_environment("az", environment)["status"] == "error"


# --- verification modes --------------------------------------------------------------------------

def deliverables_for(tmp_path: Path, config, summary, run_dir: Path, *, pdf: bool = True, markdown_extra: str = "") -> Path:
    names = artifact_names(config, AS_OF)
    out = tmp_path / "out"
    out.mkdir()
    built = insights(config, summary)
    (out / names["markdown"]).write_text(render_markdown(config, built, AS_OF, None) + markdown_extra, encoding="utf-8")
    count, notes = build_presentation(config, built, AS_OF, None, out / names["powerpoint"])
    (out / names["speaker_notes"]).write_text(json.dumps({"slides": [{"index": i, "text": t} for i, t in enumerate(notes, 1)]}), encoding="utf-8")
    if pdf:
        write_pdf(out / names["pdf"], count)
    write_report_manifest(out / names["report_manifest"], run_dir, config, out / names["powerpoint"], count, count, pdf_path=out / names["pdf"])
    return out


def failing(result: dict) -> list[str]:
    return [item["name"] for item in result["checks"] if not item["pass"]]


def test_full_mode_passes_for_recorded_provenance(tmp_path: Path) -> None:
    config, summary, run_dir = summary_for(tmp_path)
    result = verify(config, AS_OF, run_dir, deliverables_for(tmp_path, config, summary, run_dir))
    assert result["status"] == "PASS", failing(result)


def test_no_pdf_mode_is_partial_and_never_a_pass(tmp_path: Path) -> None:
    config, summary, run_dir = summary_for(tmp_path)
    result = verify(config, AS_OF, run_dir, deliverables_for(tmp_path, config, summary, run_dir, pdf=False), "no-pdf")
    assert result["status"] == "PARTIAL"


def test_legacy_runs_fail_full_mode_and_only_reach_replay_pass(tmp_path: Path) -> None:
    config, summary, run_dir = summary_for(tmp_path, legacy=True)
    out = deliverables_for(tmp_path, config, summary, run_dir)
    assert "provenance" in failing(verify(config, AS_OF, run_dir, out, "full"))
    replay = verify(config, AS_OF, run_dir, out, "replay")
    assert replay["status"] == "REPLAY_PASS"
    unknown = {item["name"]: item["actual"] for item in replay["checks"]}
    assert unknown["collected-date-consistency"] == "unknown (legacy)" and unknown["window-consistency"] == "unknown (legacy)"


def test_mixed_collection_dates_and_windows_fail(tmp_path: Path) -> None:
    config, summary, run_dir = summary_for(tmp_path)
    summary["environments"]["eval"]["collectedAtUtc"] = "2026-12-05T12:00:00+00:00"
    summary["environments"]["eval"]["window"] = {"from": "2026-06-01", "toExclusive": "2026-12-07"}
    (run_dir / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    result = verify(config, AS_OF, run_dir, deliverables_for(tmp_path, config, summary, run_dir))
    assert {"collected-date-consistency", "window-consistency"} <= set(failing(result))


def test_configured_identifiers_must_not_appear_in_deliverables(tmp_path: Path) -> None:
    config, summary, run_dir = summary_for(tmp_path)
    leaked = config.environments[0].tenant_id
    result = verify(config, AS_OF, run_dir, deliverables_for(tmp_path, config, summary, run_dir, markdown_extra=f"\ntenant {leaked}\n"))
    assert "no-identifiers" in failing(result)


def test_mixed_currency_blocks_verification(tmp_path: Path) -> None:
    config, summary, run_dir = summary_for(tmp_path)
    out = deliverables_for(tmp_path, config, summary, run_dir)
    summary["environments"]["eval"]["cost"]["currency"] = ["USD"]
    (run_dir / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    assert "currency-single" in failing(verify(config, AS_OF, run_dir, out))


def test_raw_data_changed_after_analysis_blocks_a_previously_passing_report(tmp_path: Path) -> None:
    config, summary, run_dir = summary_for(tmp_path)
    out = deliverables_for(tmp_path, config, summary, run_dir)
    assert verify(config, AS_OF, run_dir, out)["status"] == "PASS"
    raw = run_dir / "raw" / raw_cost_name("eval")
    raw.write_text(raw.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    assert {"summary-matches-raw", "report-matches-inputs"} <= set(failing(verify(config, AS_OF, run_dir, out)))


def test_summary_rewritten_after_build_is_detected(tmp_path: Path) -> None:
    config, summary, run_dir = summary_for(tmp_path)
    out = deliverables_for(tmp_path, config, summary, run_dir)
    summary["analyzedAtUtc"] = "2030-01-01T00:00:00+00:00"
    (run_dir / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    assert "report-matches-inputs" in failing(verify(config, AS_OF, run_dir, out))


def test_a_category_collected_on_another_day_fails(tmp_path: Path) -> None:
    config, summary, run_dir = summary_for(tmp_path)
    summary["environments"]["eval"]["categoryCollectedAtUtc"]["Security"] = "2026-12-08T20:00:00+00:00"
    (run_dir / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    assert "category-date-consistency" in failing(verify(config, AS_OF, run_dir, deliverables_for(tmp_path, config, summary, run_dir)))
    summary["environments"]["eval"]["categoryCollectedAtUtc"].pop("Security")
    (run_dir / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    assert "category-date-consistency" in failing(verify(config, AS_OF, run_dir, tmp_path / "out"))


def test_unparsable_pdf_and_swapped_pptx_fail_closed(tmp_path: Path) -> None:
    config, summary, run_dir = summary_for(tmp_path)
    out = deliverables_for(tmp_path, config, summary, run_dir)
    names = artifact_names(config, AS_OF)
    (out / names["pdf"]).write_bytes(b"%PDF-1.4\n/Count 9\n")
    assert "pdf-inspected" in failing(verify(config, AS_OF, run_dir, out))
    write_pdf(out / names["pdf"], 9)
    with (out / names["powerpoint"]).open("ab") as handle:
        handle.write(b"x")
    assert "pdf-paired-with-pptx" in failing(verify(config, AS_OF, run_dir, out))


def test_a_different_valid_pdf_with_the_same_page_count_is_rejected(tmp_path: Path) -> None:
    config, summary, run_dir = summary_for(tmp_path)
    out = deliverables_for(tmp_path, config, summary, run_dir)
    names = artifact_names(config, AS_OF)
    pages = len(__import__("fitz").open(str(out / names["pdf"])))
    write_pdf(out / names["pdf"], pages, text="Another document")
    assert "pdf-paired-with-pptx" in failing(verify(config, AS_OF, run_dir, out))


def test_data_collected_under_another_subscription_is_rejected(tmp_path: Path) -> None:
    config, summary, run_dir = summary_for(tmp_path)
    out = deliverables_for(tmp_path, config, summary, run_dir)
    assert verify(config, AS_OF, run_dir, out)["status"] == "PASS"
    changed = make_config(("prod", "eval"))
    other = changed.environments[0]
    assert other.identity_digest != config.environments[0].identity_digest
    swapped = type(config)(**{**config.__dict__, "environments": (other, config.environments[1])})
    assert "environment-identity" in failing(verify(swapped, AS_OF, run_dir, out))
