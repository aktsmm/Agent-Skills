"""Synthetic raw-data fixtures (no customer data). GUIDs are generated at runtime."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

from briefkit.config import Config, parse_config
from briefkit.paths import RAW_SUBDIRECTORY, raw_advisor_name, raw_cost_name

CATEGORIES = ("Cost", "Security", "HighAvailability", "OperationalExcellence")
DEFAULT_MONTHS = ("2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12")
DEFAULT_SERVICES = {
    "Virtual Machines": [100.0, 110.0, 120.0, 130.0, 140.0, 150.0, 40.0],
    "Storage": [50.0, 50.0, 50.0, 50.0, 50.0, 50.0, 12.0],
    "Azure Firewall": [30.0, 30.0, 30.0, 30.0, 30.0, 30.0, 7.0],
}
ADVISOR_GROUPS = {
    "Cost": [("Right-size or shutdown underutilized virtual machines", 5, 5), ("Consider virtual machine reserved instance to save over your on-demand costs", 8, 8)],
    "Security": [("System updates should be installed (periodically check for updates)", 9, 9), ("Enable encryption at host for virtual machines", 6, 0)],
    "HighAvailability": [("Virtual machine and disks should be in the same zone", 4, 4), ("Enable soft delete", 3, 0)],
    "OperationalExcellence": [("Explicit outbound connectivity should be configured", 2, 0), ("Enable VM insights", 7, 0)],
}


def make_config(keys: tuple[str, ...] = ("prod", "eval"), **overrides) -> Config:
    environments = [
        {"key": key, "label": f"Env {index + 1}", "tenantId": str(uuid.uuid4()), "subscriptionId": str(uuid.uuid4())}
        for index, key in enumerate(keys)
    ]
    data = {
        "schemaVersion": 2,
        "customer": {"displayName": "Example Customer"},
        "environments": environments,
        "collection": {"monthsBack": 6},
        "paths": {"runDirectory": "runs/{YYYYMMDD}", "artifactPrefix": "Azure-Brief"},
        "report": {"fontName": "Arial", "reportTimeZone": "Asia/Tokyo", "requireUnencryptedPdf": True},
        "customerSafe": {"forbiddenTerms": []},
    }
    data.update(overrides)
    return parse_config(data)


def cost_payload(months=DEFAULT_MONTHS, services=None, currency: str = "JPY", scale: float = 1.0) -> dict:
    services = services or DEFAULT_SERVICES
    rows = []
    for service, values in services.items():
        for month, value in zip(months, values):
            rows.append([value * scale, f"{month}-01T00:00:00", service, currency])
    columns = [{"name": "Cost"}, {"name": "BillingMonth"}, {"name": "ServiceName"}, {"name": "Currency"}]
    return {"properties": {"columns": columns, "rows": rows}}


def advisor_payload(category: str, resource_prefix: str = "res") -> dict:
    items = []
    for problem, count, high in ADVISOR_GROUPS[category]:
        for index in range(count):
            items.append({"properties": {"impact": "High" if index < high else "Medium", "shortDescription": {"problem": problem}, "impactedValue": f"{resource_prefix}-{index}"}})
    return {"value": items}


def write_run(run_dir: Path, config: Config, as_of: str = "2026-12-08", collected_at: str = "2026-12-07T12:00:00+00:00", legacy: bool = False, window: dict | None = None, currency: str = "JPY", **cost_kwargs) -> Path:
    raw_dir = Path(run_dir) / RAW_SUBDIRECTORY
    raw_dir.mkdir(parents=True, exist_ok=True)
    window = window or {"from": "2026-06-01", "toExclusive": "2026-12-09"}
    environments = {}
    for index, environment in enumerate(config.environments):
        (raw_dir / raw_cost_name(environment.key)).write_text(json.dumps(cost_payload(scale=1.0 + index, currency=currency, **cost_kwargs)), encoding="utf-8")
        for category in CATEGORIES:
            (raw_dir / raw_advisor_name(environment.key, category)).write_text(json.dumps(advisor_payload(category)), encoding="utf-8")
        environments[environment.key] = {"status": "succeeded"}
        if not legacy:
            environments[environment.key].update({
                "provenance": "recorded", "collectedAtUtc": collected_at, "window": window,
                "categoryCollectedAtUtc": {name: collected_at for name in ("cost", *CATEGORIES)},
                "advisorPages": {name: 1 for name in CATEGORIES},
                "identitySha256": environment.identity_digest,
            })
    manifest = {
        "schemaVersion": 1 if legacy else 2,
        "asOf": as_of,
        "dataAsOf": collected_at[:10],
        "collectionWindow": window,
        "collectedAtUtc": collected_at,
        "environments": environments,
    }
    (Path(run_dir) / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return Path(run_dir)


def write_pdf(path: Path, pages: int, text: str = "Report", encrypted_marker: bool = False) -> None:
    import fitz

    document = fitz.open()
    for _ in range(pages):
        document.new_page().insert_text((72, 72), text)
    document.save(str(path))
    document.close()
    if encrypted_marker:
        with Path(path).open("ab") as handle:
            handle.write(b"\n/Encrypt\n")


def write_report_manifest(path: Path, run_dir: Path, config: Config, pptx_path: Path, slide_count: int, pages: int, encrypted: bool = False, pdf_path: Path | None = None) -> None:
    from briefkit.publish import sha256_file
    from briefkit.summarize import input_digests

    manifest = {
        "slideCount": slide_count,
        "inputs": {**input_digests(run_dir, config), "summarySha256": sha256_file(Path(run_dir) / "summary.json")},
        "pdf": {
            "pageCount": pages, "encrypted": encrypted, "canonicalHashUnchanged": True,
            "canonicalPptxSha256": sha256_file(pptx_path).upper(),
            "pdfSha256": sha256_file(pdf_path) if pdf_path and Path(pdf_path).exists() else "",
        },
    }
    Path(path).write_text(json.dumps(manifest), encoding="utf-8")
