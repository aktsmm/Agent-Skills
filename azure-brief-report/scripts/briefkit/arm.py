"""Azure Resource Manager access helpers (read-only): CLI sign-in, tenant-scoped tokens, retried requests."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

ARM_RESOURCE = "https://management.azure.com"
COST_API_VERSION = "2023-11-01"
ADVISOR_API_VERSION = "2023-01-01"
ADVISOR_CATEGORIES = ("Cost", "Security", "HighAvailability", "OperationalExcellence")
RETRYABLE_STATUSES = {429, 500, 502, 503, 504}
MAX_ATTEMPTS = 4


class ArmError(RuntimeError):
    """An Azure access step failed in a way the caller should report per environment."""


def find_azure_cli() -> str:
    command = shutil.which("az")
    if command:
        return command
    windows_cli = Path(r"C:\Program Files\Microsoft SDKs\Azure\CLI2\wbin\az.cmd")
    if windows_cli.exists():
        return str(windows_cli)
    raise FileNotFoundError("Azure CLI was not found. Install Azure CLI before collecting data.")


def run_cli(command: list[str], capture_output: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, capture_output=capture_output, text=True, encoding="utf-8", errors="replace", check=False)


def sign_in(azure_cli: str, tenant_id: str, subscription_id: str) -> None:
    """Interactive Windows Web Account Manager sign-in; device-code flow and credentials on the command line are never used."""
    if os.name == "nt":
        broker = run_cli([azure_cli, "config", "set", "core.enable_broker_on_windows=true"])
        if broker.returncode != 0:
            raise ArmError("Unable to enable Azure CLI Web Account Manager authentication.")
    result = run_cli(
        [azure_cli, "login", "--tenant", tenant_id, "--scope", f"{ARM_RESOURCE}/.default", "--allow-no-subscriptions"],
        capture_output=False,
    )
    if result.returncode != 0:
        raise ArmError("Azure CLI sign-in did not complete successfully.")
    selected = run_cli([azure_cli, "account", "set", "--subscription", subscription_id])
    if selected.returncode != 0:
        raise ArmError("Azure CLI sign-in succeeded, but the target subscription is unavailable.")


def get_arm_token(azure_cli: str, tenant_id: str) -> str:
    result = run_cli([azure_cli, "account", "get-access-token", "--tenant", tenant_id, "--resource", ARM_RESOURCE + "/", "--output", "json"])
    if result.returncode != 0:
        raise ArmError("Unable to acquire an Azure Resource Manager token. Sign in to this tenant first.")
    access_token = json.loads(result.stdout).get("accessToken")
    if not access_token:
        raise ArmError("Azure CLI did not return an access token.")
    return access_token


def arm_request(method: str, url: str, access_token: str, body: dict | None = None) -> dict:
    headers = {"Authorization": f"Bearer {access_token}"}
    payload = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        payload = json.dumps(body).encode("utf-8")
    # Advisor nextLink values can contain a raw space inside $filter, which urllib rejects.
    url = url.replace(" ", "%20")
    for attempt in range(MAX_ATTEMPTS):
        request = urllib.request.Request(url, data=payload, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")[:500]
            if error.code not in RETRYABLE_STATUSES or attempt == MAX_ATTEMPTS - 1:
                raise ArmError(f"Azure Resource Manager returned HTTP {error.code}: {detail}") from error
            retry_after = error.headers.get("Retry-After")
            delay_seconds = int(retry_after) if retry_after and retry_after.isdigit() else 2**attempt
            print(f"ARM request returned HTTP {error.code}; retrying in {delay_seconds}s.")
            time.sleep(delay_seconds)
    raise ArmError("Azure Resource Manager request exhausted retries.")


def shift_months(value: date, months: int) -> date:
    year = value.year + ((value.month - 1 + months) // 12)
    month = ((value.month - 1 + months) % 12) + 1
    return date(year, month, 1)


# Cost Management rejects windows longer than one year; 364 days is a conservative operating limit.
MAX_WINDOW_DAYS = 364


def validate_window(start_date: date, end_date_exclusive: date) -> None:
    days = (end_date_exclusive - start_date).days
    if days > MAX_WINDOW_DAYS:
        raise ArmError(f"The cost window {start_date.isoformat()} to {end_date_exclusive.isoformat()} spans {days} days; the limit is {MAX_WINDOW_DAYS}. Reduce monthsBack.")
    if days <= 0:
        raise ArmError("The cost window is empty.")


def cost_query_body(start_date: date, end_date_exclusive: date) -> dict:
    # The API treats `to` as an inclusive date. The exclusive end is the day after the collection date,
    # so the extra day holds no data yet; plain dates are the proven request format.
    return {
        "type": "ActualCost",
        "dataSet": {
            "granularity": "Monthly",
            "aggregation": {"totalCost": {"name": "Cost", "function": "Sum"}},
            "grouping": [{"type": "Dimension", "name": "ServiceName"}],
        },
        "timeframe": "Custom",
        "timePeriod": {"from": start_date.isoformat(), "to": end_date_exclusive.isoformat()},
    }
