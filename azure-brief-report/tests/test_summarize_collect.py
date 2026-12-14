"""Tests for summarizing raw data, the ARM request helper and per-environment collection."""

from __future__ import annotations

import io
import json
import urllib.error
from pathlib import Path

import pytest

from briefkit import arm, collect
from briefkit.paths import raw_advisor_name, raw_cost_name
from briefkit.summarize import RawDataError, build_summary, parse_advisor, parse_cost
from synthetic import advisor_payload, cost_payload, make_config, write_run


def test_parse_cost_totals_months_and_services() -> None:
    parsed = parse_cost(cost_payload(months=("2026-10", "2026-11"), services={"A": [10.0, 20.0], "B": [1.0, 2.0]}, currency="USD"))
    assert parsed["currency"] == ["USD"]
    assert parsed["monthlyTotal"] == {"2026/10": 11.0, "2026/11": 22.0}
    assert list(parsed["serviceMonthly"]) == ["A", "B"]


def test_parse_advisor_groups_counts_and_high() -> None:
    parsed = parse_advisor(advisor_payload("Security"))
    assert parsed["total"] == 15 and parsed["high"] == 9
    assert parsed["groups"][0]["count"] >= parsed["groups"][1]["count"]
    assert parsed["groups"][0]["highCount"] <= parsed["groups"][0]["count"]


def test_build_summary_follows_the_configured_environments(tmp_path: Path) -> None:
    for keys in (("only",), ("a", "b", "c")):
        config = make_config(keys)
        run_dir = write_run(tmp_path / "-".join(keys), config)
        summary = build_summary(run_dir, config)
        assert list(summary["environments"]) == list(keys)
        assert set(summary["environments"][keys[0]]["advisor"]) == {"Cost", "Security", "Reliability", "OpEx"}
        assert summary["dataAsOf"] == "2026-12-07"


def test_data_date_follows_the_report_time_zone(tmp_path: Path) -> None:
    config = make_config(("prod",))
    run_dir = write_run(tmp_path / "run", config, collected_at="2026-12-07T23:30:00+00:00")
    assert build_summary(run_dir, config)["dataAsOf"] == "2026-12-08"


def test_failed_or_missing_environment_blocks_the_summary(tmp_path: Path) -> None:
    config = make_config(("prod", "eval"))
    run_dir = write_run(tmp_path / "run", config)
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    manifest["environments"]["eval"] = {"status": "failed", "reason": "x"}
    (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(RuntimeError):
        build_summary(run_dir, config)
    (run_dir / "raw" / raw_cost_name("prod")).unlink()
    manifest["environments"]["eval"] = {"status": "succeeded"}
    (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(RawDataError):
        build_summary(run_dir, config)


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def http_error(code: int, retry_after: str | None = None) -> urllib.error.HTTPError:
    headers = {"Retry-After": retry_after} if retry_after else {}
    return urllib.error.HTTPError("https://example.invalid", code, "error", headers, io.BytesIO(b"{}"))


def test_arm_request_retries_throttling_and_escapes_spaces(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[str] = []
    outcomes = [http_error(429, "0"), http_error(503), FakeResponse(b'{"ok": true}')]

    def fake_urlopen(request, timeout=0):
        seen.append(request.full_url)
        outcome = outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(arm.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(arm.time, "sleep", lambda seconds: None)
    assert arm.arm_request("GET", "https://example.invalid/x?$filter=Category eq 'Cost'", "token") == {"ok": True}
    assert len(seen) == 3 and all(" " not in url for url in seen)


def test_arm_request_gives_up_on_permanent_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(arm.urllib.request, "urlopen", lambda request, timeout=0: (_ for _ in ()).throw(http_error(403)))
    with pytest.raises(arm.ArmError):
        arm.arm_request("GET", "https://example.invalid", "token")


def test_collect_environment_writes_cost_and_every_advisor_category(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = make_config(("prod",))
    environment = config.environments[0]
    calls: list[tuple[str, str]] = []

    def fake_request(method: str, url: str, token: str, body=None):
        calls.append((method, url))
        if "CostManagement" in url:
            return cost_payload()
        if "skiptoken" in url:
            return {"value": [{"properties": {"impact": "Low", "shortDescription": {"problem": "second page"}}}]}
        first = advisor_payload("Cost")
        first["nextLink"] = url + "&skiptoken=2" if "Category%20eq%20%27Cost%27" in url or "Category eq" in url else None
        if first["nextLink"] is None:
            del first["nextLink"]
        return first

    monkeypatch.setattr(arm, "get_arm_token", lambda cli, tenant: "token")
    monkeypatch.setattr(arm, "arm_request", fake_request)
    status = collect.collect_environment("az", environment, __import__("datetime").date(2026, 6, 1), __import__("datetime").date(2026, 12, 9), tmp_path, raw_cost_name("prod"), lambda category: raw_advisor_name("prod", category))
    assert status["status"] == "succeeded" and set(status["advisor"]) == set(arm.ADVISOR_CATEGORIES)
    assert status["advisorPages"]["Cost"] == 2
    assert (tmp_path / raw_cost_name("prod")).exists()
    cost_file = json.loads((tmp_path / raw_advisor_name("prod", "Cost")).read_text(encoding="utf-8"))
    assert any(item["properties"]["shortDescription"]["problem"] == "second page" for item in cost_file["value"])
    assert sum("CostManagement" in url for _, url in calls) == 1


def test_collect_advisor_pages_rejects_missing_value_on_first_page(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(arm, "arm_request", lambda method, url, token, body=None: {"nextLink": None})
    with pytest.raises(arm.ArmError, match="value list"):
        collect.collect_advisor_pages("https://example.invalid/advisor", "token")


def test_collect_advisor_pages_rejects_missing_value_on_continuation_page(monkeypatch: pytest.MonkeyPatch) -> None:
    pages = iter([
        {"value": [{"properties": {"impact": "Low"}}], "nextLink": "https://example.invalid/advisor?page=2"},
        {"error": "truncated"},
    ])
    monkeypatch.setattr(arm, "arm_request", lambda method, url, token, body=None: next(pages))
    with pytest.raises(arm.ArmError, match="continuation page"):
        collect.collect_advisor_pages("https://example.invalid/advisor", "token")


@pytest.mark.parametrize("bad_payload", [{}, {"value": None}, {"value": "not-a-list"}])
def test_parse_advisor_rejects_missing_or_invalid_value(bad_payload: dict) -> None:
    with pytest.raises(RawDataError, match="value list"):
        parse_advisor(bad_payload)


@pytest.mark.parametrize("bad_next", [False, 0, [], {}, "", "   "])
def test_collect_advisor_pages_rejects_malformed_next_link_on_first_page(monkeypatch: pytest.MonkeyPatch, bad_next) -> None:
    monkeypatch.setattr(arm, "arm_request", lambda method, url, token, body=None: {"value": [], "nextLink": bad_next})
    with pytest.raises(arm.ArmError, match="malformed nextLink"):
        collect.collect_advisor_pages("https://example.invalid/advisor", "token")


@pytest.mark.parametrize("bad_next", [False, 0, [], {}, ""])
def test_collect_advisor_pages_rejects_malformed_next_link_on_continuation_page(monkeypatch: pytest.MonkeyPatch, bad_next) -> None:
    pages = iter([
        {"value": [], "nextLink": "https://example.invalid/advisor?page=2"},
        {"value": [], "nextLink": bad_next},
    ])
    monkeypatch.setattr(arm, "arm_request", lambda method, url, token, body=None: next(pages))
    with pytest.raises(arm.ArmError, match="malformed nextLink"):
        collect.collect_advisor_pages("https://example.invalid/advisor", "token")
