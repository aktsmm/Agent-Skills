"""Cost and Advisor insights computed once and shared by the Markdown and PowerPoint renderers."""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date, timedelta

from . import strings_ja as S
from .config import Config, Environment
from .money import format_amount
from .rules import RuleSet, priority_actions, total_counter

EARLY_MONTH_DAYS = 3


class DataError(ValueError):
    """The collected data cannot support an honest report (missing month, mixed currency, ...)."""


@dataclass(frozen=True)
class EnvReport:
    environment: Environment
    short_label: str
    summary: dict
    months: tuple[tuple[str, float], ...]

    @property
    def key(self) -> str:
        return self.environment.key

    @property
    def label(self) -> str:
        return self.environment.label

    @property
    def months_map(self) -> dict[str, float]:
        return dict(self.months)


@dataclass(frozen=True)
class Insights:
    envs: tuple[EnvReport, ...]
    months: tuple[str, ...]
    latest_month: str
    previous_month: str
    data_as_of: date
    days_in_month: int
    early_month: bool
    currency: str
    threshold: float
    latest: dict[str, float]
    previous: dict[str, float]
    projection: dict[str, float]
    assessment: dict[str, str]
    drivers: dict[str, list[dict]]
    trend: dict[str, list[dict]]
    priority_actions: list[dict]
    ruleset: RuleSet

    @property
    def summaries(self) -> list[dict]:
        return [env.summary for env in self.envs]

    @property
    def scope_label(self) -> str:
        """Short wording for 'all environments' used in headings and summaries."""
        labels = [env.label for env in self.envs]
        return "・".join(labels) if len(labels) <= 3 else f"全{len(labels)}環境"

    @property
    def total_label(self) -> str:
        return f"{self.scope_label}合計" if len(self.envs) > 1 else self.scope_label

    def counter_total(self, counter_id: str) -> int:
        return total_counter(self.ruleset, self.summaries, counter_id)[0]

    def fmt(self, value: float) -> str:
        return format_amount(value, self.currency)


def short_label(label: str) -> str:
    return label[:-1] if label.endswith("系") else label


def service_trend_table(rows: list[dict], label: str, latest_month: str, previous_month: str, threshold: float, fmt) -> list[list[str]]:
    table = [S.trend_header(label, latest_month, previous_month)]
    for row in rows:
        table.append([row["service"], fmt(row["current"]), fmt(row["projected"]), fmt(row["previous"]), S.trend_label(row["projected"], row["previous"], threshold)])
    return table


def month_key(value: date) -> str:
    return f"{value:%Y}/{value:%m}"


def previous_month_key(key: str) -> str:
    year, month = int(key[:4]), int(key[5:7])
    return f"{year - 1}/12" if month == 1 else f"{year}/{month - 1:02d}"


def covered_months(window: dict) -> set[str]:
    start = date.fromisoformat(window["from"])
    last_day = date.fromisoformat(window["toExclusive"]) - timedelta(days=1)
    months = set()
    cursor = date(start.year, start.month, 1)
    while cursor <= last_day:
        months.add(month_key(cursor))
        cursor = date(cursor.year + (cursor.month // 12), cursor.month % 12 + 1, 1)
    return months


def derive_currency(summaries: list[dict]) -> str:
    currencies = {currency for summary in summaries for currency in summary["cost"].get("currency", [])}
    if not currencies:
        raise DataError("No currency was found in the cost data.")
    if len(currencies) > 1:
        raise DataError(f"Cost data contains multiple currencies: {sorted(currencies)}.")
    return next(iter(currencies))


def align_months(environment: Environment, summary: dict, months: list[str], window: dict) -> tuple[tuple[str, float], ...]:
    """Values for every month; a month without rows counts as zero only when the query window covered it."""
    totals = {month: float(value) for month, value in summary["cost"]["monthlyTotal"].items()}
    covered = covered_months(window)
    aligned = []
    for month in months:
        if month in totals:
            aligned.append((month, totals[month]))
        elif month in covered:
            aligned.append((month, 0.0))
        else:
            raise DataError(f"Environment {environment.key} did not cover {month}; its collection window is {window['from']} to {window['toExclusive']}.")
    return tuple(aligned)


def run_rate_assessment(projected: float, previous: float, threshold: float) -> str:
    if previous == 0:
        return S.NO_COMPARISON
    change_percent = (projected - previous) / previous * 100
    if abs(change_percent) <= threshold:
        return S.FLAT_ASSESSMENT
    return S.changed_assessment(change_percent > 0)


def service_run_rate_changes(environment: dict, latest_month: str, previous_month: str, current_days: int, days_in_month: int, count: int = 3) -> list[dict]:
    changes = []
    for service, months in environment["cost"]["serviceMonthly"].items():
        current = float(months.get(latest_month, 0))
        previous = float(months.get(previous_month, 0))
        if current == 0 and previous == 0:
            continue
        projected = current / current_days * days_in_month
        changes.append({"service": service, "previous": previous, "projected": projected, "difference": projected - previous})
    return sorted(changes, key=lambda item: abs(item["difference"]), reverse=True)[:count]


def service_change_hypothesis(change: dict, threshold: float) -> str:
    previous = float(change["previous"])
    projected = float(change["projected"])
    if previous == 0:
        return S.NEW_OR_TIMING
    change_percent = (projected - previous) / previous * 100
    if abs(change_percent) <= threshold:
        return S.FLAT_SERVICE
    return S.SERVICE_CHECK


def service_trend_rows(environment: dict, latest_month: str, previous_month: str, current_days: int, days_in_month: int, count: int = 6) -> list[dict]:
    rows = []
    for service, months in environment["cost"]["serviceMonthly"].items():
        current = float(months.get(latest_month, 0))
        previous = float(months.get(previous_month, 0))
        projected = current / current_days * days_in_month
        rows.append({"service": service, "current": current, "projected": projected, "previous": previous})
    return sorted(rows, key=lambda item: max(item["projected"], item["previous"]), reverse=True)[:count]


def build_insights(summary: dict, config: Config, data_as_of: date, ruleset: RuleSet) -> Insights:
    environment_summaries = [summary["environments"][environment.key] for environment in config.environments]
    currency = derive_currency(environment_summaries)
    latest_month = month_key(data_as_of)
    previous_month = previous_month_key(latest_month)

    union = {month for item in environment_summaries for month in item["cost"]["monthlyTotal"]}
    if latest_month not in union:
        raise DataError(f"No cost rows exist for {latest_month} yet. Collect again once the current month has cost data.")
    windows = [item.get("window") or summary["collectionWindow"] for item in environment_summaries]
    covered_union = set().union(*(covered_months(window) for window in windows))
    months = sorted(month for month in (union | covered_union | {latest_month, previous_month}) if month <= latest_month)

    envs: list[EnvReport] = []
    for environment, item, window in zip(config.environments, environment_summaries, windows):
        envs.append(EnvReport(environment, short_label(environment.label), item, align_months(environment, item, months, window)))

    days_in_month = calendar.monthrange(data_as_of.year, data_as_of.month)[1]
    threshold = config.run_rate_stability_percent
    latest: dict[str, float] = {}
    previous: dict[str, float] = {}
    projection: dict[str, float] = {}
    assessment: dict[str, str] = {}
    drivers: dict[str, list[dict]] = {}
    trend: dict[str, list[dict]] = {}
    for env in envs:
        months_map = env.months_map
        latest[env.key] = months_map[latest_month]
        previous[env.key] = months_map[previous_month]
        projection[env.key] = latest[env.key] / data_as_of.day * days_in_month
        assessment[env.key] = run_rate_assessment(projection[env.key], previous[env.key], threshold)
        drivers[env.key] = service_run_rate_changes(env.summary, latest_month, previous_month, data_as_of.day, days_in_month)
        trend[env.key] = service_trend_rows(env.summary, latest_month, previous_month, data_as_of.day, days_in_month)

    return Insights(
        envs=tuple(envs),
        months=tuple(months),
        latest_month=latest_month,
        previous_month=previous_month,
        data_as_of=data_as_of,
        days_in_month=days_in_month,
        early_month=data_as_of.day <= EARLY_MONTH_DAYS,
        currency=currency,
        threshold=threshold,
        latest=latest,
        previous=previous,
        projection=projection,
        assessment=assessment,
        drivers=drivers,
        trend=trend,
        priority_actions=priority_actions(ruleset, [env.summary for env in envs]),
        ruleset=ruleset,
    )
