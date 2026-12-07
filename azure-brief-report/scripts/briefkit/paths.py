"""Resolve the workspace, config file and per-run directories without depending on script location."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from .config import Config, ConfigError

DEFAULT_CONFIG_NAME = "brief-report.config.json"
RAW_SUBDIRECTORY = "raw"
KEBAB_CATEGORIES = {
    "Cost": "cost",
    "Security": "security",
    "HighAvailability": "highavailability",
    "OperationalExcellence": "opex",
}
SUMMARY_CATEGORY_NAMES = {"HighAvailability": "Reliability", "OperationalExcellence": "OpEx"}


def resolve_workspace(argument: str | Path | None) -> Path:
    workspace = Path(argument).resolve() if argument else Path.cwd().resolve()
    if not workspace.is_dir():
        raise ConfigError(f"Workspace directory not found: {workspace}")
    return workspace


def resolve_config_path(workspace: Path, argument: str | Path | None) -> Path:
    return Path(argument).resolve() if argument else (workspace / DEFAULT_CONFIG_NAME)


def format_pattern(pattern: str, as_of: date) -> str:
    return pattern.format(
        YYYY=f"{as_of:%Y}",
        MM=f"{as_of:%m}",
        DD=f"{as_of:%d}",
        MMDD=f"{as_of:%m%d}",
        YYYYMMDD=f"{as_of:%Y%m%d}",
    )


def resolve_run_dir(config: Config, workspace: Path, as_of: date) -> Path:
    candidate = (workspace / format_pattern(config.run_directory, as_of)).resolve()
    try:
        candidate.relative_to(workspace)
    except ValueError as error:
        raise ConfigError("paths.runDirectory resolves outside the workspace.") from error
    return candidate


def artifact_names(config: Config, as_of: date) -> dict[str, str]:
    stamp = f"{as_of:%Y%m%d}"
    return {
        "stamp": stamp,
        "markdown": f"monthly-report_{stamp}.md",
        "powerpoint": f"{config.artifact_prefix}-{stamp}.pptx",
        "pdf": f"{config.artifact_prefix}-{stamp}.pdf",
        "summary": "summary.json",
        "manifest": "manifest.json",
        "report_manifest": "report-manifest.json",
        "speaker_notes": "speaker-notes.json",
        "change_notes": "change-notes.json",
    }


def raw_cost_name(environment_key: str) -> str:
    return f"cost-{environment_key}-monthly.json"


def raw_advisor_name(environment_key: str, category: str) -> str:
    return f"advisor-{environment_key}-{KEBAB_CATEGORIES[category]}.json"
