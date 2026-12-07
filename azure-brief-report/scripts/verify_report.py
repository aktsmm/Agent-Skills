"""Verify generated report deliverables before distribution.

Exit codes: 0 = PASS (distributable), 3 = PARTIAL or REPLAY_PASS (checked but not distributable),
1 = FAIL, 2 = usage or input error.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from briefkit.config import ConfigError, load_config  # noqa: E402
from briefkit.paths import resolve_config_path, resolve_run_dir, resolve_workspace  # noqa: E402
from briefkit.verify import verify  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workspace", help="Workspace root (default: current directory).")
    parser.add_argument("--config", help="Config file (default: <workspace>/brief-report.config.json).")
    parser.add_argument("--as-of", type=date.fromisoformat, required=True)
    parser.add_argument("--run-dir", help="Run directory with raw data, manifest and summary (default: from the config).")
    parser.add_argument("--deliverables-dir", help="Directory holding the generated deliverables (default: the run directory).")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--allow-no-pdf", action="store_true", help="Skip PDF checks; the result is PARTIAL and not distributable.")
    mode.add_argument("--replay", action="store_true", help="Verify a historical run without per-environment provenance; REPLAY_PASS is not distributable.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    mode = "no-pdf" if args.allow_no_pdf else "replay" if args.replay else "full"
    try:
        workspace = resolve_workspace(args.workspace)
        config = load_config(resolve_config_path(workspace, args.config))
        run_dir = Path(args.run_dir).resolve() if args.run_dir else resolve_run_dir(config, workspace, args.as_of)
        deliverables = Path(args.deliverables_dir).resolve() if args.deliverables_dir else run_dir
        result = verify(config, args.as_of, run_dir, deliverables, mode)
    except (ConfigError, FileNotFoundError) as error:
        print(f"verify_report: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return {"PASS": 0, "FAIL": 1}.get(result["status"], 3)


if __name__ == "__main__":
    sys.exit(main())
