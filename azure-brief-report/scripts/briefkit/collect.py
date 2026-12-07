"""Read-only collection of Cost Management and Advisor data per environment, with provenance."""

from __future__ import annotations

import json
import shutil
import urllib.parse
from datetime import date, datetime, timezone
from pathlib import Path

from . import arm
from .config import Environment
from .paths import raw_advisor_name, raw_cost_name

MAX_COST_PAGES = 50


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)


def archive_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def supersede_run(run_dir: Path) -> Path | None:
    """Move an existing run into .superseded/<UTC time>/ instead of deleting or overwriting it."""
    run_dir = Path(run_dir)
    children = [child for child in run_dir.iterdir() if child.name != ".superseded"] if run_dir.exists() else []
    if not children:
        return None
    target = run_dir / ".superseded" / archive_stamp()
    target.mkdir(parents=True)
    for child in children:
        shutil.move(str(child), str(target / child.name))
    return target


def archive_environment_raw(raw_dir: Path, environment_key: str) -> list[Path]:
    """Archive the previous raw files of one environment before it is collected again."""
    raw_dir = Path(raw_dir)
    names = [raw_cost_name(environment_key), *(raw_advisor_name(environment_key, category) for category in arm.ADVISOR_CATEGORIES)]
    existing = [raw_dir / name for name in names if (raw_dir / name).exists()]
    if not existing:
        return []
    target = raw_dir.parent / ".superseded" / archive_stamp() / "raw"
    target.mkdir(parents=True, exist_ok=True)
    for path in existing:
        shutil.move(str(path), str(target / path.name))
    return existing


def collect_advisor_pages(url: str, access_token: str) -> dict:
    first_page = arm.arm_request("GET", url, access_token)
    recommendations = list(first_page.get("value", []))
    next_link = first_page.get("nextLink")
    while next_link:
        page = arm.arm_request("GET", next_link, access_token)
        recommendations.extend(page.get("value", []))
        next_link = page.get("nextLink")
    return {"value": recommendations}


def collect_cost_pages(url: str, access_token: str, body: dict) -> tuple[dict, int]:
    """Follow Cost Management nextLink pages; refuse to return a partial or malformed result."""
    payload = arm.arm_request("POST", url, access_token, body)
    properties = payload.get("properties", payload)
    if not isinstance(properties.get("rows"), list):
        raise arm.ArmError("Cost Management returned a page without a rows list; refusing to treat it as zero cost.")
    rows = list(properties["rows"])
    pages = 1
    next_link = properties.get("nextLink")
    while next_link:
        if pages >= MAX_COST_PAGES:
            raise arm.ArmError(f"Cost Management returned more than {MAX_COST_PAGES} pages; refusing to use partial data.")
        page = arm.arm_request("POST", next_link, access_token, body)
        page_properties = page.get("properties", page)
        if not isinstance(page_properties.get("rows"), list):
            raise arm.ArmError("Cost Management returned a page without a rows list; refusing to use partial data.")
        rows.extend(page_properties["rows"])
        next_link = page_properties.get("nextLink")
        pages += 1
    properties["rows"] = rows
    properties.pop("nextLink", None)
    return payload, pages


def collect_environment(
    azure_cli: str,
    environment: Environment,
    start_date: date,
    end_date_exclusive: date,
    raw_dir: Path,
    cost_name: str,
    advisor_name_for,
) -> dict:
    arm.validate_window(start_date, end_date_exclusive)
    collected_at = datetime.now(timezone.utc).isoformat()
    token = arm.get_arm_token(azure_cli, environment.tenant_id)
    base = f"https://management.azure.com/subscriptions/{environment.subscription_id}"
    cost_url = f"{base}/providers/Microsoft.CostManagement/query?api-version={arm.COST_API_VERSION}"
    cost_payload, cost_pages = collect_cost_pages(cost_url, token, arm.cost_query_body(start_date, end_date_exclusive))
    write_json(raw_dir / cost_name, cost_payload)
    category_times = {"cost": datetime.now(timezone.utc).isoformat()}

    advisor_status = {}
    for category in arm.ADVISOR_CATEGORIES:
        filter_expression = urllib.parse.quote(f"Category eq '{category}'", safe="")
        advisor_url = f"{base}/providers/Microsoft.Advisor/recommendations?api-version={arm.ADVISOR_API_VERSION}&$filter={filter_expression}"
        write_json(raw_dir / advisor_name_for(category), collect_advisor_pages(advisor_url, token))
        advisor_status[category] = "succeeded"
        category_times[category] = datetime.now(timezone.utc).isoformat()
    return {
        "status": "succeeded",
        "provenance": "recorded",
        "collectedAtUtc": collected_at,
        "identitySha256": environment.identity_digest,
        "categoryCollectedAtUtc": category_times,
        "window": {"from": start_date.isoformat(), "toExclusive": end_date_exclusive.isoformat()},
        "cost": "succeeded",
        "costPages": cost_pages,
        "advisor": advisor_status,
    }
