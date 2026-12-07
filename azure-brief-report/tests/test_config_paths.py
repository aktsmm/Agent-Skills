"""Tests for briefkit.config, paths and dates."""

from __future__ import annotations

import copy
import json
from datetime import date
from pathlib import Path

import pytest

from briefkit import dates
from briefkit.config import ConfigError, load_config, parse_config
from briefkit.paths import artifact_names, raw_advisor_name, raw_cost_name, resolve_config_path, resolve_run_dir, resolve_workspace

EXAMPLE = Path(__file__).resolve().parents[1] / "assets" / "config.example.json"


def base() -> dict:
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def mutated(change) -> dict:
    data = copy.deepcopy(base())
    change(data)
    return data


def test_example_config_is_valid() -> None:
    config = load_config(EXAMPLE)
    assert [environment.key for environment in config.environments] == ["prod", "eval"]
    assert config.months_back == 6 and config.time_zone == "Asia/Tokyo"


INVALID_CASES = {
    "wrong-schema-version": lambda d: d.update(schemaVersion=1),
    "unknown-top-level-key": lambda d: d.update(surprise=True),
    "missing-display-name": lambda d: d["customer"].pop("displayName"),
    "no-environments": lambda d: d.update(environments=[]),
    "too-many-environments": lambda d: d.update(environments=[{**d["environments"][0], "key": f"env{i}"} for i in range(9)]),
    "duplicate-key": lambda d: d["environments"][1].update(key="prod"),
    "bad-key-characters": lambda d: d["environments"][0].update(key="Prod_1"),
    "bad-tenant-guid": lambda d: d["environments"][0].update(tenantId="not-a-guid"),
    "bad-subscription-guid": lambda d: d["environments"][0].update(subscriptionId="1234"),
    "label-too-long": lambda d: d["environments"][0].update(label="x" * 21),
    "months-back-zero": lambda d: d["collection"].update(monthsBack=0),
    "months-back-twelve": lambda d: d["collection"].update(monthsBack=12),
    "unknown-time-zone": lambda d: d["report"].update(reportTimeZone="Mars/Olympus"),
    "run-directory-absolute": lambda d: d["paths"].update(runDirectory="C:/reports/{YYYYMMDD}"),
    "run-directory-parent-escape": lambda d: d["paths"].update(runDirectory="../{YYYYMMDD}"),
    "run-directory-without-date": lambda d: d["paths"].update(runDirectory="brief-report/latest"),
    "run-directory-unknown-placeholder": lambda d: d["paths"].update(runDirectory="brief-report/{CUSTOMER}"),
    "artifact-prefix-with-slash": lambda d: d["paths"].update(artifactPrefix="a/b"),
    "stability-out-of-range": lambda d: d["report"].update(runRateStabilityPercent=0),
    "forbidden-terms-not-strings": lambda d: d["customerSafe"].update(forbiddenTerms=[1]),
}


@pytest.mark.parametrize("name", sorted(INVALID_CASES))
def test_invalid_config_is_rejected(name: str) -> None:
    with pytest.raises(ConfigError):
        parse_config(mutated(INVALID_CASES[name]))


def test_missing_and_malformed_files_are_reported(tmp_path: Path) -> None:
    with pytest.raises(ConfigError):
        load_config(tmp_path / "absent.json")
    broken = tmp_path / "broken.json"
    broken.write_text("{", encoding="utf-8")
    with pytest.raises(ConfigError):
        load_config(broken)


def test_run_directory_does_not_depend_on_current_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = parse_config(mutated(lambda d: d["paths"].update(runDirectory="meetings/{YYYY}/{MMDD}-review/brief-report")))
    workspace = tmp_path / "ws"
    workspace.mkdir()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    first = resolve_run_dir(config, resolve_workspace(workspace), date(2026, 12, 8))
    monkeypatch.chdir(elsewhere)
    second = resolve_run_dir(config, resolve_workspace(workspace), date(2026, 12, 8))
    assert first == second == (workspace / "meetings" / "2026" / "1208-review" / "brief-report").resolve()


def test_workspace_defaults_to_current_directory_and_config_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    workspace = resolve_workspace(None)
    assert workspace == tmp_path.resolve()
    assert resolve_config_path(workspace, None) == workspace / "brief-report.config.json"
    with pytest.raises(ConfigError):
        resolve_workspace(tmp_path / "missing")


def test_artifact_and_raw_names_match_the_established_contract() -> None:
    config = parse_config(base())
    names = artifact_names(config, date(2026, 12, 8))
    assert names["powerpoint"] == "Azure-Brief-20261208.pptx" and names["markdown"] == "monthly-report_20261208.md"
    assert raw_cost_name("prod") == "cost-prod-monthly.json"
    assert raw_advisor_name("eval", "OperationalExcellence") == "advisor-eval-opex.json"
    assert raw_advisor_name("eval", "HighAvailability") == "advisor-eval-highavailability.json"


def test_data_as_of_uses_the_configured_time_zone() -> None:
    tokyo = parse_config(base())
    utc = parse_config(mutated(lambda d: d["report"].update(reportTimeZone="UTC")))
    stamp = "2026-12-07T23:30:00+00:00"
    assert dates.data_as_of(stamp, tokyo) == date(2026, 12, 8)
    assert dates.data_as_of(stamp, utc) == date(2026, 12, 7)
    with pytest.raises(ConfigError):
        dates.data_as_of("2026-12-07T23:30:00", tokyo)
