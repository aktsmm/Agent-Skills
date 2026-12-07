"""Tests for the cost drill-down helpers and CLI argument handling."""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from briefkit import arm, drill
from briefkit.config import ConfigError
from synthetic import make_config

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "drill_cost_change.py"


def test_body_uses_inclusive_dates_and_optional_service_filter() -> None:
    body = drill.build_body(date(2026, 11, 22), date(2026, 12, 7), "Daily", ["ResourceId"], ["Virtual Machines"], "ActualCost")
    assert body["timePeriod"] == {"from": "2026-11-22T00:00:00Z", "to": "2026-12-07T23:59:59Z"}
    assert body["dataset"]["filter"]["dimensions"]["values"] == ["Virtual Machines"]
    assert "filter" not in drill.build_body(date(2026, 11, 22), date(2026, 12, 7), "Monthly", ["ServiceName"], None, "AmortizedCost")["dataset"]


def test_too_many_grouping_dimensions_are_rejected() -> None:
    with pytest.raises(ConfigError):
        drill.build_body(date(2026, 1, 1), date(2026, 1, 2), "Daily", ["a", "b", "c", "d"], None, "ActualCost")


def test_pivot_sums_by_key_and_shortens_resource_ids() -> None:
    rows = [
        {"Cost": 10.0, "UsageDate": 20261125, "ResourceId": "/subscriptions/x/resourceGroups/g/providers/p/vm1"},
        {"Cost": 5.0, "UsageDate": 20261125, "ResourceId": "/subscriptions/x/resourceGroups/g/providers/p/vm1"},
        {"Cost": 7.0, "UsageDate": 20261126, "ResourceId": "/subscriptions/x/resourceGroups/g/providers/p/vm2"},
    ]
    periods, table = drill.pivot(rows, ["ResourceId"], "Daily")
    assert periods == ["20261125", "20261126"]
    assert table == {"vm1": {"20261125": 15.0}, "vm2": {"20261126": 7.0}}


def test_run_drill_enforces_the_window_limit_before_calling_azure(monkeypatch: pytest.MonkeyPatch) -> None:
    config = make_config(("prod",))
    called = []
    monkeypatch.setattr(arm, "get_arm_token", lambda cli, tenant: called.append(tenant) or "t")
    with pytest.raises(arm.ArmError):
        drill.run_drill("az", config, config.environments[0], date(2025, 1, 1), date(2026, 12, 7), "Monthly", ["ServiceName"], None, "ActualCost")
    assert called == []


def test_run_drill_reads_pages_and_pivots(monkeypatch: pytest.MonkeyPatch) -> None:
    config = make_config(("prod",))
    payload = {"properties": {"columns": [{"name": "Cost"}, {"name": "UsageDate"}, {"name": "ServiceName"}], "rows": [[3.0, 20261201, "A"], [4.0, 20261201, "B"]]}}
    monkeypatch.setattr(arm, "get_arm_token", lambda cli, tenant: "t")
    monkeypatch.setattr(arm, "arm_request", lambda method, url, token, body=None: json.loads(json.dumps(payload)))
    periods, table = drill.run_drill("az", config, config.environments[0], date(2026, 12, 1), date(2026, 12, 7), "Daily", ["ServiceName"], None, "ActualCost")
    assert periods == ["20261201"] and table == {"A": {"20261201": 3.0}, "B": {"20261201": 4.0}}


def test_cli_rejects_an_unknown_environment_key(tmp_path: Path) -> None:
    config = make_config(("alpha",))
    (tmp_path / "brief-report.config.json").write_text(json.dumps(config.raw), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--workspace", str(tmp_path), "--environment", "beta", "--from", "2026-12-01", "--to", "2026-12-07", "--group-by", "ServiceName"],
        capture_output=True, text=True, encoding="utf-8",
    )
    assert result.returncode == 2 and "beta" in result.stderr
