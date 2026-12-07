"""Load and validate the customer config (schema version 2)."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

SCHEMA_VERSION = 2
MAX_ENVIRONMENTS = 8
MAX_LABEL_LENGTH = 20
MIN_MONTHS_BACK, MAX_MONTHS_BACK = 1, 11
KEY_PATTERN = re.compile(r"^[a-z0-9-]+$")
GUID_PATTERN = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
PATH_PLACEHOLDERS = {"YYYY", "MM", "DD", "MMDD", "YYYYMMDD"}
TOP_LEVEL_KEYS = {"schemaVersion", "customer", "environments", "collection", "paths", "report", "customerSafe"}


class ConfigError(ValueError):
    """The config file is missing, malformed or violates the schema."""


@dataclass(frozen=True)
class Environment:
    key: str
    label: str
    tenant_id: str
    subscription_id: str

    @property
    def identity_digest(self) -> str:
        """Hash of tenant and subscription, recorded at collection so data cannot be reused under a changed identity."""
        return hashlib.sha256(f"{self.tenant_id}|{self.subscription_id}".lower().encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Config:
    display_name: str
    environments: tuple[Environment, ...]
    months_back: int
    run_directory: str
    artifact_prefix: str
    font_name: str
    time_zone: str
    run_rate_stability_percent: float
    require_unencrypted_pdf: bool
    distribution: dict[str, str] = field(default_factory=dict)
    forbidden_terms: tuple[str, ...] = ()
    other_high_enabled: bool = True
    other_high_limit: int = 3
    priority_rules_file: str | None = None
    problem_labels_file: str | None = None
    raw: dict = field(default_factory=dict, repr=False)

    def environment(self, key: str) -> Environment:
        for environment in self.environments:
            if environment.key == key:
                return environment
        raise ConfigError(f"Unknown environment key: {key}")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ConfigError(message)


def string_value(section: dict, key: str, where: str) -> str:
    value = section.get(key)
    require(isinstance(value, str) and value.strip() != "", f"{where}.{key} must be a non-empty string.")
    return value.strip()


def validate_run_directory(pattern: str) -> None:
    require(not Path(pattern).is_absolute() and ".." not in Path(pattern).parts, "paths.runDirectory must be a relative path without '..'.")
    placeholders = set(re.findall(r"\{([^{}]*)\}", pattern))
    require(bool(placeholders), "paths.runDirectory must contain a date placeholder such as {YYYYMMDD}.")
    unknown = placeholders - PATH_PLACEHOLDERS
    require(not unknown, f"paths.runDirectory has unknown placeholders: {sorted(unknown)}.")


def parse_config(data: dict) -> Config:
    require(isinstance(data, dict), "The config root must be an object.")
    require(data.get("schemaVersion") == SCHEMA_VERSION, f"schemaVersion must be {SCHEMA_VERSION}.")
    unknown_keys = set(data) - TOP_LEVEL_KEYS
    require(not unknown_keys, f"Unknown top-level keys: {sorted(unknown_keys)}.")

    customer = data.get("customer", {})
    require(isinstance(customer, dict), "customer must be an object.")
    display_name = string_value(customer, "displayName", "customer")

    raw_environments = data.get("environments")
    require(isinstance(raw_environments, list) and raw_environments, "environments must be a non-empty list.")
    require(len(raw_environments) <= MAX_ENVIRONMENTS, f"At most {MAX_ENVIRONMENTS} environments are supported.")
    environments: list[Environment] = []
    for index, item in enumerate(raw_environments):
        where = f"environments[{index}]"
        require(isinstance(item, dict), f"{where} must be an object.")
        key = string_value(item, "key", where)
        require(KEY_PATTERN.fullmatch(key) is not None, f"{where}.key must match {KEY_PATTERN.pattern}.")
        require(all(existing.key != key for existing in environments), f"Duplicate environment key: {key}.")
        label = string_value(item, "label", where)
        require(len(label) <= MAX_LABEL_LENGTH, f"{where}.label must be at most {MAX_LABEL_LENGTH} characters.")
        tenant_id = string_value(item, "tenantId", where)
        subscription_id = string_value(item, "subscriptionId", where)
        require(GUID_PATTERN.fullmatch(tenant_id) is not None, f"{where}.tenantId must be a GUID (xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx).")
        require(GUID_PATTERN.fullmatch(subscription_id) is not None, f"{where}.subscriptionId must be a GUID (xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx).")
        environments.append(Environment(key, label, tenant_id, subscription_id))

    collection = data.get("collection", {})
    require(isinstance(collection, dict), "collection must be an object.")
    months_back = collection.get("monthsBack", 6)
    require(isinstance(months_back, int) and not isinstance(months_back, bool) and MIN_MONTHS_BACK <= months_back <= MAX_MONTHS_BACK,
            f"collection.monthsBack must be an integer from {MIN_MONTHS_BACK} to {MAX_MONTHS_BACK}.")

    paths = data.get("paths", {})
    require(isinstance(paths, dict), "paths must be an object.")
    run_directory = string_value(paths, "runDirectory", "paths")
    validate_run_directory(run_directory)
    artifact_prefix = paths.get("artifactPrefix", "Azure-Brief")
    require(isinstance(artifact_prefix, str) and re.fullmatch(r"[A-Za-z0-9._-]+", artifact_prefix) is not None,
            "paths.artifactPrefix may contain only letters, digits, '.', '_' and '-'.")

    report = data.get("report", {})
    require(isinstance(report, dict), "report must be an object.")
    time_zone = report.get("reportTimeZone", "Asia/Tokyo")
    require(isinstance(time_zone, str), "report.reportTimeZone must be a string.")
    try:
        ZoneInfo(time_zone)
    except (ZoneInfoNotFoundError, ValueError) as error:
        raise ConfigError(f"report.reportTimeZone is not a known time zone ({error}). Install the tzdata package if needed.") from error
    stability = report.get("runRateStabilityPercent", 5.0)
    require(isinstance(stability, (int, float)) and not isinstance(stability, bool) and 0 < stability <= 50,
            "report.runRateStabilityPercent must be a number greater than 0 and at most 50.")
    require(isinstance(report.get("requireUnencryptedPdf", True), bool), "report.requireUnencryptedPdf must be true or false.")
    distribution = report.get("distribution", {})
    require(isinstance(distribution, dict) and all(isinstance(value, str) for value in distribution.values()),
            "report.distribution must map names to strings.")
    font_name = report.get("fontName", "Yu Gothic UI")
    require(isinstance(font_name, str) and font_name.strip() != "", "report.fontName must be a non-empty string.")

    other_high = report.get("otherHighRecommendations", {})
    require(isinstance(other_high, dict), "report.otherHighRecommendations must be an object.")
    other_high_enabled = other_high.get("enabled", True)
    other_high_limit = other_high.get("limit", 3)
    require(isinstance(other_high_enabled, bool), "report.otherHighRecommendations.enabled must be true or false.")
    require(isinstance(other_high_limit, int) and not isinstance(other_high_limit, bool) and 1 <= other_high_limit <= 10,
            "report.otherHighRecommendations.limit must be an integer from 1 to 10.")
    rule_files: dict[str, str | None] = {}
    for key in ("priorityRulesFile", "problemLabelsFile"):
        value = report.get(key)
        require(value is None or (isinstance(value, str) and value.strip() != "" and not Path(value).is_absolute() and ".." not in Path(value).parts),
                f"report.{key} must be a relative path without '..'.")
        rule_files[key] = value

    customer_safe = data.get("customerSafe", {})
    require(isinstance(customer_safe, dict), "customerSafe must be an object.")
    forbidden = customer_safe.get("forbiddenTerms", [])
    require(isinstance(forbidden, list) and all(isinstance(term, str) and term for term in forbidden),
            "customerSafe.forbiddenTerms must be a list of non-empty strings.")

    return Config(
        display_name=display_name,
        environments=tuple(environments),
        months_back=months_back,
        run_directory=run_directory,
        artifact_prefix=artifact_prefix,
        font_name=font_name.strip(),
        time_zone=time_zone,
        run_rate_stability_percent=float(stability),
        require_unencrypted_pdf=bool(report.get("requireUnencryptedPdf", True)),
        distribution=dict(distribution),
        forbidden_terms=tuple(forbidden),
        other_high_enabled=other_high_enabled,
        other_high_limit=other_high_limit,
        priority_rules_file=rule_files["priorityRulesFile"],
        problem_labels_file=rule_files["problemLabelsFile"],
        raw=data,
    )


def load_config(path: Path) -> Config:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError as error:
        raise ConfigError(f"Config file not found: {path}") from error
    except json.JSONDecodeError as error:
        raise ConfigError(f"Config file is not valid JSON: {error}") from error
    try:
        return parse_config(data)
    except ConfigError as error:
        raise ConfigError(f"{Path(path).name}: {error}") from error