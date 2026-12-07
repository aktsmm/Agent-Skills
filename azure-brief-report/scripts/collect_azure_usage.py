"""Collect Azure Cost Management and Advisor data (read-only) for every configured environment.

Dry run by default; pass --collect to call Azure. --login only signs in (interactive Windows Web
Account Manager) and can be used without --collect. The cost window always ends on the collection
date (not the meeting date), so --as-of only names the run. An existing run is never overwritten:
--supersede archives it under .superseded/ first, and --environment re-collects single
environments into the existing run (their previous raw files are archived).
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from briefkit import arm  # noqa: E402
from briefkit.collect import archive_environment_raw, collect_environment, supersede_run, write_json  # noqa: E402
from briefkit.config import ConfigError, load_config  # noqa: E402
from briefkit.dates import data_as_of  # noqa: E402
from briefkit.paths import RAW_SUBDIRECTORY, raw_advisor_name, raw_cost_name, resolve_config_path, resolve_run_dir, resolve_workspace  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workspace", help="Workspace root (default: current directory).")
    parser.add_argument("--config", help="Config file (default: <workspace>/brief-report.config.json).")
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today(), help="Report (meeting) date; names the run directory.")
    parser.add_argument("--months-back", type=int, default=None)
    parser.add_argument("--collect", action="store_true")
    parser.add_argument("--login", action="store_true")
    parser.add_argument("--supersede", action="store_true", help="Archive an existing run under .superseded/ and collect everything again (confirm with the user first).")
    parser.add_argument("--environment", action="append", help="Environment key to collect again into the existing run (repeatable).")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        workspace = resolve_workspace(args.workspace)
        config = load_config(resolve_config_path(workspace, args.config))
        known = {environment.key for environment in config.environments}
        unknown = [key for key in (args.environment or []) if key not in known]
        if unknown:
            raise ConfigError(f"Unknown environment key(s): {', '.join(unknown)}")
        months_back = args.months_back if args.months_back is not None else config.months_back
        collected_at = datetime.now(timezone.utc)
        collected_date = data_as_of(collected_at.isoformat(), config)
        start_date = arm.shift_months(collected_date.replace(day=1), -months_back)
        end_date_exclusive = collected_date + timedelta(days=1)
        arm.validate_window(start_date, end_date_exclusive)
    except (ConfigError, FileNotFoundError, arm.ArmError) as error:
        print(f"collect_azure_usage: {error}", file=sys.stderr)
        return 2

    run_dir = resolve_run_dir(config, workspace, args.as_of)
    raw_dir = run_dir / RAW_SUBDIRECTORY
    manifest_path = run_dir / "manifest.json"
    targets = [environment for environment in config.environments if not args.environment or environment.key in args.environment]

    print(f"Report date: {args.as_of.isoformat()}")
    print(f"Collection date: {collected_date.isoformat()}")
    print(f"Cost window: {start_date.isoformat()} to {end_date_exclusive.isoformat()} (end exclusive)")
    print("Target environments: " + ", ".join(environment.label for environment in targets))
    print("Advisor categories: " + ", ".join(arm.ADVISOR_CATEGORIES))
    print(f"Output directory: {run_dir}")

    try:
        azure_cli = arm.find_azure_cli() if (args.login or args.collect) else ""
    except FileNotFoundError as error:
        print(f"collect_azure_usage: {error}", file=sys.stderr)
        return 2
    if args.login:
        for environment in targets:
            arm.sign_in(azure_cli, environment.tenant_id, environment.subscription_id)
        print("Signed in to every target environment.")

    if not args.collect:
        print("Dry run only. Re-run with --collect to acquire read-only Azure data.")
        return 0

    partial = bool(args.environment)
    if partial and not manifest_path.exists():
        print("collect_azure_usage: --environment needs an existing run (manifest.json is missing).", file=sys.stderr)
        return 2
    if not partial and manifest_path.exists():
        if not args.supersede:
            print(f"collect_azure_usage: {run_dir} already holds a run. Use --supersede to archive it and collect again.", file=sys.stderr)
            return 2
        archived = supersede_run(run_dir)
        print(f"Previous run archived in {archived}")
    if partial:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["schemaVersion"] = 2
    else:
        manifest = {
            "schemaVersion": 2,
            "asOf": args.as_of.isoformat(),
            "collectionWindow": {"from": start_date.isoformat(), "toExclusive": end_date_exclusive.isoformat()},
            "environments": {},
        }

    failures = []
    for environment in targets:
        try:
            if partial:
                archive_environment_raw(raw_dir, environment.key)
            manifest["environments"][environment.key] = collect_environment(
                azure_cli, environment, start_date, end_date_exclusive, raw_dir,
                raw_cost_name(environment.key), lambda category, key=environment.key: raw_advisor_name(key, category),
            )
            print(f"Collected {environment.label}.")
        except (arm.ArmError, json.JSONDecodeError) as error:
            manifest["environments"][environment.key] = {"status": "failed", "reason": str(error)}
            failures.append(environment.key)
            print(f"Failed to collect {environment.label}.")

    latest = max((entry["collectedAtUtc"] for entry in manifest["environments"].values() if entry.get("collectedAtUtc")), default=collected_at.isoformat())
    manifest["collectedAtUtc"] = latest
    manifest["dataAsOf"] = data_as_of(latest, config).isoformat()
    write_json(manifest_path, manifest)
    if failures:
        print("Collection is incomplete: " + ", ".join(failures))
        return 2
    print(f"Collection completed for {len(targets)} environment(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
