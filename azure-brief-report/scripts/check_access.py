"""Check that the signed-in user can read Cost Management and Advisor in every configured environment.

Read-only. Run after signing in (collect_azure_usage.py --login) and before --collect.
Exit codes: 0 = all environments ready, 1 = at least one environment is not ready, 2 = usage error.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from briefkit import arm  # noqa: E402
from briefkit.access import check_environment  # noqa: E402
from briefkit.config import ConfigError, load_config  # noqa: E402
from briefkit.paths import resolve_config_path, resolve_workspace  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workspace", help="Workspace root (default: current directory).")
    parser.add_argument("--config", help="Config file (default: <workspace>/brief-report.config.json).")
    args = parser.parse_args()
    try:
        workspace = resolve_workspace(args.workspace)
        config = load_config(resolve_config_path(workspace, args.config))
        azure_cli = arm.find_azure_cli()
    except (ConfigError, FileNotFoundError) as error:
        print(f"check_access: {error}", file=sys.stderr)
        return 2
    not_ready = 0
    for environment in config.environments:
        outcome = check_environment(azure_cli, environment)
        detail = f" - {outcome['reason']}" if outcome["reason"] else ""
        print(f"{environment.label} ({environment.key}): {outcome['status']}{detail}")
        not_ready += outcome["status"] != "ok"
    return 1 if not_ready else 0


if __name__ == "__main__":
    sys.exit(main())
