"""Build summary.json from a collected raw-data run (environment-driven)."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from briefkit.config import ConfigError, load_config  # noqa: E402
from briefkit.paths import resolve_config_path, resolve_run_dir, resolve_workspace  # noqa: E402
from briefkit.summarize import build_summary  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", help="Workspace root (default: current directory).")
    parser.add_argument("--config", help="Config file (default: <workspace>/brief-report.config.json).")
    parser.add_argument("--as-of", type=date.fromisoformat, required=True)
    parser.add_argument("--run-dir", help="Run directory (default: derived from the config).")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        workspace = resolve_workspace(args.workspace)
        config = load_config(resolve_config_path(workspace, args.config))
        run_dir = Path(args.run_dir).resolve() if args.run_dir else resolve_run_dir(config, workspace, args.as_of)
        summary = build_summary(run_dir, config)
    except (ConfigError, FileNotFoundError, RuntimeError) as error:
        print(f"analyze_azure_usage: {error}", file=sys.stderr)
        return 2
    output_path = run_dir / "summary.json"
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, ensure_ascii=False, indent=2)
    print(f"Summary: {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
