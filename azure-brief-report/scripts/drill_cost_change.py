"""Explain a cost change by drilling into Cost Management (read-only).

Example: daily cost of one service split by resource around a suspected change date.
  python drill_cost_change.py --environment prod --from 2026-11-22 --to 2026-12-07 \
    --granularity Daily --group-by ResourceId --service "Virtual Machines" --min-cost 300

Suggested order: Daily by ServiceName, then ResourceId, then MeterSubCategory / ChargeType /
PricingModel; compare with the Azure activity log for the same days. Cost Management throttles
heavily: run one query at a time and wait when HTTP 429 appears.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from briefkit import arm  # noqa: E402
from briefkit.config import ConfigError, load_config  # noqa: E402
from briefkit.drill import run_drill  # noqa: E402
from briefkit.paths import resolve_config_path, resolve_workspace  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workspace", help="Workspace root (default: current directory).")
    parser.add_argument("--config", help="Config file (default: <workspace>/brief-report.config.json).")
    parser.add_argument("--environment", required=True, help="Environment key from the config.")
    parser.add_argument("--from", dest="start", type=date.fromisoformat, required=True)
    parser.add_argument("--to", dest="end", type=date.fromisoformat, required=True, help="Inclusive end date.")
    parser.add_argument("--granularity", choices=("Daily", "Monthly"), default="Daily")
    parser.add_argument("--group-by", nargs="+", required=True, help="e.g. ResourceId MeterSubCategory ChargeType PricingModel ServiceName")
    parser.add_argument("--service", nargs="*", help="Filter ServiceName values (e.g. 'Virtual Machines').")
    parser.add_argument("--cost-type", choices=("ActualCost", "AmortizedCost"), default="ActualCost")
    parser.add_argument("--min-cost", type=float, default=0.0, help="Hide rows whose largest period cost is below this value.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        workspace = resolve_workspace(args.workspace)
        config = load_config(resolve_config_path(workspace, args.config))
        environment = config.environment(args.environment)
        periods, table = run_drill(arm.find_azure_cli(), config, environment, args.start, args.end, args.granularity, args.group_by, args.service, args.cost_type)
    except (ConfigError, FileNotFoundError, arm.ArmError) as error:
        print(f"drill_cost_change: {error}", file=sys.stderr)
        return 2
    print("key".ljust(60), *[period[-4:] if args.granularity == "Daily" else period[:6] for period in periods])
    for key, values in sorted(table.items(), key=lambda item: -max(item[1].values())):
        if max(values.values()) < args.min_cost:
            continue
        print(key[:60].ljust(60), *[f"{values.get(period, 0):>8,.0f}" for period in periods])
    return 0


if __name__ == "__main__":
    sys.exit(main())
