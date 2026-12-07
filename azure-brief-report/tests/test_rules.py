"""Tests for aggregation rules, priority actions, the other-high fallback and rule-file validation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from briefkit.config import ConfigError, parse_config
from briefkit.rules import REQUIRED_COUNTERS, environment_counter, load_ruleset, other_high_groups, per_environment_counts, priority_actions, total_counter
from synthetic import make_config


def env(**groups: list[tuple[str, int, int]]) -> dict:
    """An environment summary from {category: [(problem, count, high), ...]}."""
    advisor = {name: {"groups": []} for name in ("Cost", "Security", "Reliability", "OpEx")}
    for category, items in groups.items():
        advisor[category]["groups"] = [{"problem": problem, "count": count, "highCount": high} for problem, count, high in items]
    return {"advisor": advisor}


@pytest.fixture()
def ruleset():
    return load_ruleset(make_config())


def test_sum_counter_adds_every_matching_group_and_max_group_uses_the_largest(ruleset) -> None:
    environment = env(
        Cost=[("Right-size or shutdown A", 10, 4), ("Right-size or shutdown B", 4, 1), ("Consider reserved instance (3 year)", 12, 6), ("Consider reserved instance (1 year)", 9, 9)],
    )
    assert environment_counter(ruleset, environment, "right_size") == (14, 5)
    assert environment_counter(ruleset, environment, "reservations") == (12, 6)
    assert environment_counter(ruleset, env(), "reservations") == (0, 0)


def test_counters_total_across_environments_with_distinct_counts(ruleset) -> None:
    environments = [env(Security=[("periodically check for updates", n, 0)]) for n in (3, 5, 7, 11, 13)]
    assert total_counter(ruleset, environments, "updates") == (39, 0)
    assert per_environment_counts(ruleset, environments, "updates") == [3, 5, 7, 11, 13]


def test_actions_are_hidden_when_nothing_matches(ruleset) -> None:
    assert priority_actions(ruleset, [env(), env()]) == []


def test_cost_action_prefers_right_size_and_falls_back_to_reservations(ruleset) -> None:
    both = [env(Cost=[("Right-size or shutdown", 2, 0), ("Consider reserved instance", 5, 0)])]
    only_reservation = [env(Cost=[("Consider reserved instance", 5, 1)])]
    primary = [row for row in priority_actions(ruleset, both) if row["priority"] == "P2"]
    fallback = [row for row in priority_actions(ruleset, only_reservation) if row["priority"] == "P2"]
    assert len(primary) == 1 and "低使用率VM" in primary[0]["scope"]
    assert len(fallback) == 1 and "VM RI" in fallback[0]["scope"] and "5件（High 1）" in fallback[0]["scope"]


def test_other_high_groups_exclude_covered_groups_merge_environments_and_respect_the_limit(ruleset) -> None:
    environments = [
        env(Security=[("Enable disk encryption", 4, 4), ("periodically check for updates", 9, 9)], Reliability=[("Zone redundancy for storage", 3, 3)]),
        env(Security=[("Enable disk encryption", 6, 5)], OpEx=[("Use the new feature", 2, 2), ("Low only", 8, 0)], Cost=[("Another cost item", 1, 1)]),
    ]
    found = other_high_groups(ruleset, environments)
    assert [item["problem"] for item in found] == ["Enable disk encryption", "Zone redundancy for storage", "Use the new feature"]
    assert found[0]["count"] == 10 and found[0]["highCount"] == 9
    assert all(item["problem"] != "periodically check for updates" for item in found)


def test_other_high_row_is_appended_only_when_enabled_and_present() -> None:
    environments = [env(Security=[("Enable disk encryption", 4, 4)])]
    enabled = priority_actions(load_ruleset(make_config()), environments)
    disabled = priority_actions(load_ruleset(make_config(report={"otherHighRecommendations": {"enabled": False}})), environments)
    assert [row["priority"] for row in enabled] == ["P5"] and "Enable disk encryption" in enabled[0]["scope"]
    assert disabled == []
    assert priority_actions(load_ruleset(make_config()), [env(Security=[("Low item", 3, 0)])]) == []


def test_custom_rule_files_override_the_defaults(tmp_path: Path) -> None:
    rules = {
        "schemaVersion": 1,
        "counters": {
            **{counter_id: {"category": "Cost", "terms": [f"unused {counter_id}"], "aggregate": "sum"} for counter_id in REQUIRED_COUNTERS},
            "special": {"category": "Cost", "terms": ["special thing"], "aggregate": "sum"},
        },
        "actions": [{"id": "x", "priority": "P1", "action": "Handle", "scope": "Special {special}", "impact": "高", "feasibility": "中", "decision": "d", "timing": "t", "when": {"anyPositive": ["special"]}}],
        "otherHighAction": {"priority": "P9", "action": "o", "impact": "高", "feasibility": "中", "decision": "d", "timing": "t"},
    }
    (tmp_path / "rules.json").write_text(json.dumps(rules), encoding="utf-8")
    config = make_config(report={"priorityRulesFile": "rules.json", "otherHighRecommendations": {"enabled": False}})
    result = priority_actions(load_ruleset(config, tmp_path), [env(Cost=[("A special thing", 3, 1)])])
    assert [row["scope"] for row in result] == ["Special 3件（High 1）"]


@pytest.mark.parametrize(
    "mutate",
    [
        lambda r: r["counters"]["updates"].update(aggregate="average"),
        lambda r: r["counters"]["updates"].update(terms=[]),
        lambda r: r["actions"][0].update(when={"anyPositive": ["missing"]}),
        lambda r: r["actions"][0].update(when={"sometimes": []}),
        lambda r: r["actions"][0].pop("scope"),
        lambda r: r.update(schemaVersion=2),
        lambda r: r.pop("otherHighAction"),
    ],
)
def test_invalid_rule_files_are_rejected(tmp_path: Path, mutate) -> None:
    from briefkit.rules import ASSETS_DIR

    rules = json.loads((ASSETS_DIR / "priority-rules.json").read_text(encoding="utf-8"))
    mutate(rules)
    (tmp_path / "rules.json").write_text(json.dumps(rules), encoding="utf-8")
    with pytest.raises(ConfigError):
        load_ruleset(make_config(report={"priorityRulesFile": "rules.json"}), tmp_path)


@pytest.mark.parametrize("report", [{"otherHighRecommendations": {"limit": 0}}, {"otherHighRecommendations": {"enabled": "yes"}}, {"priorityRulesFile": "../x.json"}, {"problemLabelsFile": "C:/x.json"}])
def test_invalid_rule_settings_in_the_config_are_rejected(report: dict) -> None:
    base = {
        "schemaVersion": 2,
        "customer": {"displayName": "X"},
        "environments": [{"key": "a", "label": "A", "tenantId": "11111111-1111-1111-1111-111111111111", "subscriptionId": "22222222-2222-2222-2222-222222222222"}],
        "paths": {"runDirectory": "r/{YYYYMMDD}"},
        "report": report,
    }
    with pytest.raises(ConfigError):
        parse_config(base)
