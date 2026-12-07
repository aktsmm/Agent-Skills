"""Pre-flight check of the permissions needed for collection (read-only)."""

from __future__ import annotations

import fnmatch

from . import arm
from .config import Environment

REQUIRED_ACTIONS = ("Microsoft.CostManagement/query/read", "Microsoft.Advisor/recommendations/read")
PERMISSIONS_API_VERSION = "2022-04-01"


def action_allowed(blocks: list[dict], action: str) -> bool:
    target = action.lower()
    allowed = False
    for block in blocks:
        if any(fnmatch.fnmatchcase(target, pattern.lower()) for pattern in block.get("actions", [])) and not any(
            fnmatch.fnmatchcase(target, pattern.lower()) for pattern in block.get("notActions", [])
        ):
            allowed = True
    return allowed


def effective_permissions(environment: Environment, token: str) -> list[dict]:
    url = f"https://management.azure.com/subscriptions/{environment.subscription_id}/providers/Microsoft.Authorization/permissions?api-version={PERMISSIONS_API_VERSION}"
    blocks: list[dict] = []
    while url:
        page = arm.arm_request("GET", url, token)
        blocks.extend(page.get("value", []))
        url = page.get("nextLink")
    return blocks


def check_environment(azure_cli: str, environment: Environment) -> dict:
    result = {"key": environment.key, "label": environment.label, "status": "ok", "missing": [], "reason": ""}
    try:
        token = arm.get_arm_token(azure_cli, environment.tenant_id)
        blocks = effective_permissions(environment, token)
    except arm.ArmError as error:
        return {**result, "status": "error", "reason": str(error)}
    missing = [action for action in REQUIRED_ACTIONS if not action_allowed(blocks, action)]
    if missing:
        return {**result, "status": "missing-permission", "missing": missing, "reason": "The signed-in user cannot read: " + ", ".join(missing)}
    return result
