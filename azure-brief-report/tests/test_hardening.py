"""Negative tests from the independent code review: malformed raw data, custom rule files, analysis binding."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from briefkit.config import ConfigError
from briefkit.rules import REQUIRED_COUNTERS, load_ruleset
from briefkit.summarize import RawDataError, build_summary, parse_cost
from synthetic import cost_payload, make_config, write_run


def payload_with(rows, columns=None) -> dict:
    columns = columns or [{"name": "Cost"}, {"name": "BillingMonth"}, {"name": "ServiceName"}, {"name": "Currency"}]
    return {"properties": {"columns": columns, "rows": rows}}


@pytest.mark.parametrize(
    "payload",
    [
        {"properties": {"columns": []}},
        payload_with([[1.0, "2026-12-01T00:00:00", "VM"]]),
        payload_with([[1.0, "2026-12-01T00:00:00", "VM", ""]]),
        payload_with([["abc", "2026-12-01T00:00:00", "VM", "JPY"]]),
        payload_with([[1.0, "December", "VM", "JPY"]]),
        payload_with(["not-a-row"]),
    ],
)
def test_malformed_cost_data_is_rejected_instead_of_becoming_zero(payload: dict) -> None:
    with pytest.raises(RawDataError):
        parse_cost(payload)


def test_a_valid_empty_rows_list_is_accepted() -> None:
    assert parse_cost(payload_with([]))["monthlyTotal"] == {}


def test_numeric_usage_dates_are_accepted_and_invalid_months_are_not() -> None:
    parsed = parse_cost(payload_with([[2.0, 20261101, "VM", "JPY"], [3.0, "2026-12-01T00:00:00", "VM", "JPY"]]))
    assert parsed["monthlyTotal"] == {"2026/11": 2.0, "2026/12": 3.0}
    with pytest.raises(RawDataError):
        parse_cost(payload_with([[2.0, 20261301, "VM", "JPY"]]))


@pytest.mark.parametrize(
    "columns, row",
    [
        ([{"name": "Cost"}, {"name": "BillingMonth"}, {"name": "Currency"}, {"name": "Other"}], [1.0, "2026-12-01", "JPY", "x"]),
        ([{"name": "Cost"}, {"name": "BillingMonth"}, {"name": "ServiceName"}, {"name": "ServiceName"}], [1.0, "2026-12-01", "VM", "JPY"]),
    ],
)
def test_cost_columns_must_be_present_and_distinct(columns: list[dict], row: list) -> None:
    with pytest.raises(RawDataError):
        parse_cost(payload_with([row], columns))


@pytest.mark.parametrize("currency, service", [(None, "VM"), ("JPY", None)])
def test_null_currency_or_service_is_rejected(currency, service) -> None:
    with pytest.raises(RawDataError):
        parse_cost(payload_with([[1.0, "2026-12-01", service, currency]]))


def test_cost_pages_without_rows_are_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    from briefkit import arm, collect

    pages = iter([{"properties": {"rows": [[1]], "nextLink": "next"}}, {"properties": {}}])
    monkeypatch.setattr(arm, "arm_request", lambda *args, **kwargs: next(pages))
    with pytest.raises(arm.ArmError, match="rows list"):
        collect.collect_cost_pages("url", "token", {})


def test_missing_and_corrupt_raw_files_explain_how_to_recover(tmp_path: Path) -> None:
    config = make_config(("prod",))
    run_dir = write_run(tmp_path / "run", config)
    victim = run_dir / "raw" / "advisor-prod-security.json"
    victim.unlink()
    with pytest.raises(RawDataError, match="Collect that environment again"):
        build_summary(run_dir, config)
    victim.write_text("{not json", encoding="utf-8")
    with pytest.raises(RawDataError, match="not valid JSON"):
        build_summary(run_dir, config)


def test_summary_records_raw_hashes_and_category_times(tmp_path: Path) -> None:
    config = make_config(("prod",))
    summary = build_summary(write_run(tmp_path / "run", config), config)
    assert set(summary["inputs"]) == {"manifestSha256", "raw"} and len(summary["inputs"]["raw"]) == 5
    assert set(summary["environments"]["prod"]["categoryCollectedAtUtc"]) == {"cost", "Cost", "Security", "HighAvailability", "OperationalExcellence"}


def test_a_rules_file_without_the_counters_the_report_reads_fails_up_front(tmp_path: Path) -> None:
    default = json.loads((Path(__file__).resolve().parents[1] / "assets" / "priority-rules.json").read_text(encoding="utf-8"))
    for missing in REQUIRED_COUNTERS:
        rules = json.loads(json.dumps(default))
        del rules["counters"][missing]
        rules["actions"] = []
        (tmp_path / "rules.json").write_text(json.dumps(rules), encoding="utf-8")
        config = make_config(("prod",), report={"fontName": "Arial", "reportTimeZone": "Asia/Tokyo", "requireUnencryptedPdf": True, "priorityRulesFile": "rules.json"})
        with pytest.raises(ConfigError, match=missing):
            load_ruleset(config, tmp_path)
