"""Shared leak-detection patterns for the skill repository scan and deliverable verification.

Two groups exist on purpose:
- REPO_PATTERNS describe environment details that must never appear anywhere: in the skill
  sources, tests, assets, or in customer-facing deliverables.
- DELIVERABLE_ONLY_TERMS describe operational text (commands, tool names) that must not reach a
  customer-facing report. Skill documentation legitimately describes them, so the repository
  scan does not apply this group.
"""

from __future__ import annotations

import re

REPO_PATTERNS: dict[str, re.Pattern[str]] = {
    "windows-user-path": re.compile(r"[A-Za-z]:[\\/]+Users[\\/]", re.IGNORECASE),
    "synced-folder-path": re.compile(r"OneDrive\s*-\s*\S", re.IGNORECASE),
    "internal-mail-domain": re.compile(r"@[A-Za-z0-9.-]*microsoft\.com\b", re.IGNORECASE),
    "internal-sharepoint-host": re.compile(r"\b[A-Za-z0-9-]*(?:microsoftapc|sharepoint)[A-Za-z0-9.-]*\.com\b", re.IGNORECASE),
}

DELIVERABLE_ONLY_TERMS: tuple[str, ...] = ("az login", "get-access-token", "WorkIQ")

GUID_PATTERN = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")


def is_placeholder_guid(value: str) -> bool:
    """A placeholder GUID repeats a single hex digit (nil GUID included)."""
    return len(set(value.replace("-", "").lower())) == 1


def find_real_guids(text: str) -> list[str]:
    return [match for match in GUID_PATTERN.findall(text) if not is_placeholder_guid(match)]


def find_repo_pattern_hits(text: str) -> list[str]:
    return [name for name, pattern in REPO_PATTERNS.items() if pattern.search(text)]


def find_deliverable_hits(text: str) -> list[str]:
    lowered = text.lower()
    hits = [term for term in DELIVERABLE_ONLY_TERMS if term.lower() in lowered]
    hits.extend(find_repo_pattern_hits(text))
    return hits
