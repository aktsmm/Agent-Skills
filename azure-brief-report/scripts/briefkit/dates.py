"""Report time zone handling (replaces hardcoded UTC+9 offsets)."""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .config import Config, ConfigError


def report_time_zone(config: Config) -> ZoneInfo:
    try:
        return ZoneInfo(config.time_zone)
    except ZoneInfoNotFoundError as error:
        raise ConfigError(f"Time zone data for {config.time_zone} is unavailable. Install the tzdata package.") from error


def data_as_of(collected_at_utc: str, config: Config) -> date:
    """The collection date in the report time zone; run rates use this date, never the meeting date."""
    collected = datetime.fromisoformat(collected_at_utc)
    if collected.tzinfo is None:
        raise ConfigError("collectedAtUtc must include a UTC offset.")
    return collected.astimezone(report_time_zone(config)).date()
