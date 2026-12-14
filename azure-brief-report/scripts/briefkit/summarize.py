"""Turn a collected raw-data run into the structured summary consumed by the report builders."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from .config import Config
from .dates import data_as_of
from .paths import RAW_SUBDIRECTORY, SUMMARY_CATEGORY_NAMES, raw_advisor_name, raw_cost_name
from .arm import ADVISOR_CATEGORIES
from .publish import sha256_file

CHANGE_NOTES_NAME = "change-notes.json"


def input_digests(run_dir: Path, config: Config) -> dict:
    """SHA-256 of every input a report depends on, so a stale summary or report is detectable."""
    run_dir = Path(run_dir)
    raw_dir = run_dir / RAW_SUBDIRECTORY
    names = []
    for environment in config.environments:
        names.append(raw_cost_name(environment.key))
        names.extend(raw_advisor_name(environment.key, category) for category in ADVISOR_CATEGORIES)

    def digest(path: Path):
        return sha256_file(path) if path.exists() else None

    return {
        "manifestSha256": digest(run_dir / "manifest.json"),
        "raw": {name: digest(raw_dir / name) for name in sorted(names)},
        "changeNotesSha256": digest(run_dir / CHANGE_NOTES_NAME),
    }


class RawDataError(RuntimeError):
    """Collected raw data is missing, malformed or inconsistent; analysis refuses to guess."""


def load_json(path: Path):
    try:
        with Path(path).open(encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError as error:
        raise RawDataError(f"Raw file is missing: {Path(path).name}. Collect that environment again (collect_azure_usage.py --environment <key>).") from error
    except json.JSONDecodeError as error:
        raise RawDataError(f"Raw file is not valid JSON: {Path(path).name} ({error}). Collect that environment again.") from error


def find_column(columns: list[dict], names: set[str], fallback: int) -> int:
    for index, column in enumerate(columns):
        if str(column.get("name", "")).casefold() in names:
            return index
    return fallback


def month_key(value) -> str | None:
    """YYYY/MM from an ISO date (2026-12-01T00:00:00) or a numeric YYYYMMDD usage date; None when invalid."""
    text = str(value).strip()
    if re.fullmatch(r"\d{8}", text):
        year, month = text[:4], text[4:6]
    elif re.match(r"\d{4}-\d{2}(-\d{2})?", text):
        year, month = text[:4], text[5:7]
    else:
        return None
    return f"{year}/{month}" if 1 <= int(month) <= 12 else None


def parse_cost(payload: dict) -> dict:
    properties = payload.get("properties", payload) if isinstance(payload, dict) else None
    if not isinstance(properties, dict) or not isinstance(properties.get("rows"), list):
        raise RawDataError("Cost data has no rows list; refusing to treat it as zero cost.")
    rows = properties["rows"]
    columns = properties.get("columns") or []
    if columns:
        cost_index = find_column(columns, {"cost", "pretaxcost"}, -1)
        month_index = find_column(columns, {"usagedate", "billingmonth", "usage_start"}, -1)
        service_index = find_column(columns, {"servicename", "service_name"}, -1)
        currency_index = find_column(columns, {"currency", "billingcurrency"}, -1)
        indexes = [cost_index, month_index, service_index, currency_index]
        if min(indexes) < 0 or len(set(indexes)) != 4:
            raise RawDataError("Cost columns must include distinct cost, month, service and currency columns.")
    else:
        cost_index, month_index, service_index, currency_index = 0, 1, 2, 3
    monthly_total: dict[str, float] = defaultdict(float)
    service_monthly: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    currencies: set[str] = set()

    for position, row in enumerate(rows):
        if not isinstance(row, list) or len(row) <= max(cost_index, month_index, service_index, currency_index):
            raise RawDataError(f"Cost row {position} is malformed or has too few columns.")
        month = month_key(row[month_index])
        if month is None:
            raise RawDataError(f"Cost row {position} has an unrecognised month value.")
        try:
            cost = float(row[cost_index])
        except (TypeError, ValueError) as error:
            raise RawDataError(f"Cost row {position} has a non-numeric cost.") from error
        if row[currency_index] is None or not str(row[currency_index]).strip():
            raise RawDataError(f"Cost row {position} has no currency.")
        currency = str(row[currency_index]).strip()
        if row[service_index] is None:
            raise RawDataError(f"Cost row {position} has no service name.")
        service = str(row[service_index])
        monthly_total[month] += cost
        service_monthly[service][month] += cost
        currencies.add(currency)

    return {
        "currency": sorted(currencies),
        "monthlyTotal": dict(sorted(monthly_total.items())),
        "serviceMonthly": {
            service: dict(sorted(months.items()))
            for service, months in sorted(service_monthly.items(), key=lambda item: -sum(item[1].values()))
        },
    }


RAW_ADVISOR_CATEGORY = {SUMMARY_CATEGORY_NAMES.get(c, c): c for c in ADVISOR_CATEGORIES}


def advisor_category_validated(env_summary: dict, summary_category: str) -> bool:
    advisor_pages = env_summary.get("advisorPages")
    raw_category = RAW_ADVISOR_CATEGORY.get(summary_category, summary_category)
    if not isinstance(advisor_pages, dict):
        return False
    pages = advisor_pages.get(raw_category)
    return isinstance(pages, int) and not isinstance(pages, bool) and pages >= 1


def parse_advisor(payload: dict | list) -> dict:
    if isinstance(payload, list):
        items = payload
    elif isinstance(payload, dict) and isinstance(payload.get("value"), list):
        items = payload["value"]
    else:
        raise RawDataError("Advisor payload has no valid value list; refusing to treat it as zero recommendations.")
    impacts: dict[str, int] = defaultdict(int)
    groups: dict[str, list[dict]] = defaultdict(list)
    for item in items:
        properties = item.get("properties", item)
        impact = str(properties.get("impact", "Unknown"))
        problem = str(properties.get("shortDescription", {}).get("problem", "Unknown"))
        resource = str(properties.get("impactedValue", ""))
        impacts[impact] += 1
        groups[problem].append({"impact": impact, "resource": resource})

    grouped = []
    for problem, recommendations in sorted(groups.items(), key=lambda item: -len(item[1])):
        grouped.append(
            {
                "problem": problem,
                "count": len(recommendations),
                "highCount": sum(item["impact"] == "High" for item in recommendations),
                "sampleResources": [item["resource"] for item in recommendations[:3] if item["resource"]],
            }
        )
    return {"total": len(items), "high": impacts["High"], "medium": impacts["Medium"], "low": impacts["Low"], "groups": grouped}


def build_summary(run_dir: Path, config: Config) -> dict:
    manifest_path = Path(run_dir) / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Collection manifest is missing: {manifest_path}")
    manifest = load_json(manifest_path)
    raw_dir = Path(run_dir) / RAW_SUBDIRECTORY
    summary = {
        "schemaVersion": 1,
        "asOf": manifest["asOf"],
        "dataAsOf": data_as_of(manifest["collectedAtUtc"], config).isoformat(),
        "collectedAtUtc": manifest["collectedAtUtc"],
        "collectionWindow": manifest["collectionWindow"],
        "analyzedAtUtc": datetime.now(timezone.utc).isoformat(),
        "inputs": {key: value for key, value in input_digests(run_dir, config).items() if key != "changeNotesSha256"},
        "environments": {},
    }
    for environment in config.environments:
        status = manifest["environments"].get(environment.key, {})
        if status.get("status") == "failed":
            raise RuntimeError(f"Collection failed for {environment.key}; do not analyze incomplete data.")
        cost = parse_cost(load_json(raw_dir / raw_cost_name(environment.key)))
        advisor = {}
        for category in ADVISOR_CATEGORIES:
            summary_name = SUMMARY_CATEGORY_NAMES.get(category, category)
            advisor[summary_name] = parse_advisor(load_json(raw_dir / raw_advisor_name(environment.key, category)))
        recorded = bool(status.get("window") and status.get("collectedAtUtc"))
        summary["environments"][environment.key] = {
            "cost": cost,
            "advisor": advisor,
            "window": status.get("window") or manifest["collectionWindow"],
            "collectedAtUtc": status.get("collectedAtUtc") or manifest["collectedAtUtc"],
            "categoryCollectedAtUtc": status.get("categoryCollectedAtUtc"),
            "advisorPages": status.get("advisorPages"),
            "identitySha256": status.get("identitySha256"),
            "provenance": "recorded" if recorded else "legacy",
        }
    return summary
