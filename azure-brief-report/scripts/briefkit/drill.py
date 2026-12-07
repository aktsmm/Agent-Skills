"""Read-only Cost Management drill-down helpers for explaining a service-level cost change."""

from __future__ import annotations

from collections import defaultdict
from datetime import date

from . import arm
from .collect import collect_cost_pages
from .config import Config, ConfigError, Environment

MAX_GROUPS = 3  # Cost Management accepts at most two to three grouping dimensions per query.


def build_body(start: date, end_inclusive: date, granularity: str, group_by: list[str], services: list[str] | None, cost_type: str) -> dict:
    if len(group_by) > MAX_GROUPS:
        raise ConfigError(f"At most {MAX_GROUPS} --group-by dimensions are supported.")
    dataset: dict = {
        "granularity": granularity,
        "aggregation": {"totalCost": {"name": "Cost", "function": "Sum"}},
        "grouping": [{"type": "Dimension", "name": name} for name in group_by],
    }
    if services:
        dataset["filter"] = {"dimensions": {"name": "ServiceName", "operator": "In", "values": services}}
    return {
        "type": cost_type,
        "timeframe": "Custom",
        "timePeriod": {"from": f"{start.isoformat()}T00:00:00Z", "to": f"{end_inclusive.isoformat()}T23:59:59Z"},
        "dataset": dataset,
    }


def pivot(rows: list[dict], group_by: list[str], granularity: str) -> tuple[list[str], dict[str, dict[str, float]]]:
    period_column = "UsageDate" if granularity == "Daily" else "BillingMonth"
    table: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for row in rows:
        key = " | ".join(str(row[name]).rsplit("/", 1)[-1] for name in group_by)
        table[key][str(row[period_column])] += float(row["Cost"])
    periods = sorted({period for values in table.values() for period in values})
    return periods, {key: dict(values) for key, values in table.items()}


def run_drill(azure_cli: str, config: Config, environment: Environment, start: date, end_inclusive: date, granularity: str, group_by: list[str], services: list[str] | None, cost_type: str) -> tuple[list[str], dict[str, dict[str, float]]]:
    arm.validate_window(start, end_inclusive)
    token = arm.get_arm_token(azure_cli, environment.tenant_id)
    url = f"https://management.azure.com/subscriptions/{environment.subscription_id}/providers/Microsoft.CostManagement/query?api-version={arm.COST_API_VERSION}"
    payload, _ = collect_cost_pages(url, token, build_body(start, end_inclusive, granularity, group_by, services, cost_type))
    properties = payload.get("properties", payload)
    columns = [column["name"] for column in properties["columns"]]
    rows = [dict(zip(columns, values)) for values in properties["rows"]]
    return pivot(rows, group_by, granularity)
