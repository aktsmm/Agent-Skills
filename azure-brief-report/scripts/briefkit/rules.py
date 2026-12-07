"""Advisor counters, problem wording and priority actions driven by editable JSON rules."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from . import strings_ja as S
from .config import Config, ConfigError

ASSETS_DIR = Path(__file__).resolve().parents[2] / "assets"
AGGREGATES = ("sum", "max_group")
WHEN_KEYS = {"anyPositive", "allZero"}
ACTION_FIELDS = ("id", "priority", "action", "scope", "impact", "feasibility", "decision", "timing")
# The Markdown and slide renderers read these counters by id, so a replacement rules file must define them.
REQUIRED_COUNTERS = ("updates", "encryption", "zones", "outbound", "right_size", "reservations", "unattached_disks")


@dataclass(frozen=True)
class Counter:
    id: str
    category: str
    terms: tuple[str, ...]
    aggregate: str


@dataclass(frozen=True)
class RuleSet:
    problem_labels: tuple[tuple[str, str], ...]
    counters: dict[str, Counter]
    actions: tuple[dict, ...]
    other_high_action: dict
    other_high_enabled: bool
    other_high_limit: int


def read_rules_json(path: Path, what: str) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ConfigError(f"Cannot read {what} ({path}): {error}") from error
    if data.get("schemaVersion") != 1:
        raise ConfigError(f"{what} must have schemaVersion 1.")
    return data


def load_ruleset(config: Config, workspace: Path | None = None) -> RuleSet:
    def resolve(override: str | None, default_name: str) -> Path:
        if override:
            return (Path(workspace or Path.cwd()) / override).resolve()
        return ASSETS_DIR / default_name

    labels_data = read_rules_json(resolve(config.problem_labels_file, "advisor-problem-ja.json"), "problem labels")
    rules_data = read_rules_json(resolve(config.priority_rules_file, "priority-rules.json"), "priority rules")

    labels = []
    for entry in labels_data.get("labels", []):
        if not (isinstance(entry, list) and len(entry) == 2 and all(isinstance(item, str) and item for item in entry)):
            raise ConfigError("Each problem label must be a [term, label] pair of non-empty strings.")
        labels.append((entry[0].casefold(), entry[1]))

    counters: dict[str, Counter] = {}
    for counter_id, definition in rules_data.get("counters", {}).items():
        terms = definition.get("terms")
        if not (isinstance(terms, list) and terms and all(isinstance(term, str) and term for term in terms)):
            raise ConfigError(f"Counter {counter_id} needs a non-empty terms list.")
        if definition.get("aggregate") not in AGGREGATES:
            raise ConfigError(f"Counter {counter_id} aggregate must be one of {AGGREGATES}.")
        if not isinstance(definition.get("category"), str):
            raise ConfigError(f"Counter {counter_id} needs a category.")
        counters[counter_id] = Counter(counter_id, definition["category"], tuple(term.casefold() for term in terms), definition["aggregate"])

    missing_counters = [counter_id for counter_id in REQUIRED_COUNTERS if counter_id not in counters]
    if missing_counters:
        raise ConfigError(f"Priority rules must define the counters used by the report: {missing_counters}.")

    actions = []
    for action in rules_data.get("actions", []):
        missing = [name for name in ACTION_FIELDS if not isinstance(action.get(name), str)]
        if missing:
            raise ConfigError(f"Action {action.get('id', '?')} is missing fields: {missing}.")
        when = action.get("when", {})
        if set(when) - WHEN_KEYS:
            raise ConfigError(f"Action {action['id']} has unknown when keys: {sorted(set(when) - WHEN_KEYS)}.")
        for name in (*when.get("anyPositive", []), *when.get("allZero", [])):
            if name not in counters:
                raise ConfigError(f"Action {action['id']} refers to unknown counter {name}.")
        actions.append(action)

    other = rules_data.get("otherHighAction", {})
    if not all(isinstance(other.get(name), str) for name in ("priority", "action", "impact", "feasibility", "decision", "timing")):
        raise ConfigError("otherHighAction needs priority, action, impact, feasibility, decision and timing.")
    return RuleSet(tuple(labels), counters, tuple(actions), other, config.other_high_enabled, config.other_high_limit)


def group_matches(group: dict, terms: tuple[str, ...]) -> bool:
    problem = group["problem"].casefold()
    return all(term in problem for term in terms)


def environment_counter(ruleset: RuleSet, environment: dict, counter_id: str) -> tuple[int, int]:
    counter = ruleset.counters[counter_id]
    groups = [group for group in environment["advisor"][counter.category]["groups"] if group_matches(group, counter.terms)]
    if not groups:
        return 0, 0
    if counter.aggregate == "max_group":
        largest = max(groups, key=lambda group: (int(group["count"]), int(group["highCount"])))
        return int(largest["count"]), int(largest["highCount"])
    return sum(int(group["count"]) for group in groups), sum(int(group["highCount"]) for group in groups)


def total_counter(ruleset: RuleSet, environments: list[dict], counter_id: str) -> tuple[int, int]:
    pairs = [environment_counter(ruleset, environment, counter_id) for environment in environments]
    return sum(count for count, _ in pairs), sum(high for _, high in pairs)


def per_environment_counts(ruleset: RuleSet, environments: list[dict], counter_id: str) -> list[int]:
    return [environment_counter(ruleset, environment, counter_id)[0] for environment in environments]


def japanese_problem(ruleset: RuleSet, problem: str) -> str:
    lowered = problem.casefold()
    for term, label in ruleset.problem_labels:
        if term in lowered:
            return label
    return problem


def condition_holds(when: dict, totals: dict[str, int]) -> bool:
    any_positive = when.get("anyPositive")
    if any_positive is not None and not any(totals[name] > 0 for name in any_positive):
        return False
    return all(totals[name] == 0 for name in when.get("allZero", []))


def other_high_groups(ruleset: RuleSet, environments: list[dict]) -> list[dict]:
    """High-impact groups that no counter covers, merged across environments and ranked by High count."""
    merged: dict[tuple[str, str], list[int]] = {}
    for environment in environments:
        for category, block in environment["advisor"].items():
            for group in block["groups"]:
                if any(counter.category == category and group_matches(group, counter.terms) for counter in ruleset.counters.values()):
                    continue
                entry = merged.setdefault((category, group["problem"]), [0, 0])
                entry[0] += int(group["count"])
                entry[1] += int(group["highCount"])
    ranked = [(high, count, category, problem) for (category, problem), (count, high) in merged.items() if high > 0]
    ranked.sort(key=lambda item: (-item[0], -item[1], item[2], item[3]))
    return [{"category": category, "problem": problem, "count": count, "highCount": high} for high, count, category, problem in ranked[: ruleset.other_high_limit]]


def priority_actions(ruleset: RuleSet, environments: list[dict]) -> list[dict]:
    pairs = {counter_id: total_counter(ruleset, environments, counter_id) for counter_id in ruleset.counters}
    totals = {counter_id: count for counter_id, (count, _) in pairs.items()}
    scopes = {counter_id: S.advisor_scope(count, high) for counter_id, (count, high) in pairs.items()}
    result = []
    for action in ruleset.actions:
        if not condition_holds(action.get("when", {}), totals):
            continue
        row = {name: action[name] for name in ("priority", "action", "impact", "feasibility", "decision", "timing")}
        row["scope"] = action["scope"].format(**scopes)
        result.append(row)
    if ruleset.other_high_enabled:
        extras = other_high_groups(ruleset, environments)
        if extras:
            template = ruleset.other_high_action
            row = {name: template[name] for name in ("priority", "action", "impact", "feasibility", "decision", "timing")}
            row["scope"] = " / ".join(f"{japanese_problem(ruleset, item['problem'])} {S.advisor_scope(item['count'], item['highCount'])}" for item in extras)
            result.append(row)
    return result
