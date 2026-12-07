"""End-to-end pipeline through real PowerPoint (COM): analyze, build, PDF export and the full verification gate.

Skipped when PowerPoint is not installed. Set BRIEF_E2E_RENDER_DIR to keep the generated PDFs for review.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from synthetic import make_config, write_run

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def powerpoint_available() -> bool:
    if os.name != "nt" or not (shutil.which("pwsh") or shutil.which("powershell")):
        return False
    try:
        import winreg

        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"PowerPoint.Application"))
        return True
    except OSError:
        return False


pytestmark = pytest.mark.skipif(not powerpoint_available(), reason="PowerPoint COM is required")


def run_script(name: str, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCRIPTS / name), *arguments], capture_output=True, text=True, encoding="utf-8", errors="replace")


def long_labels(count: int) -> list[str]:
    return [f"Environment-Number-{index + 1}"[:20] for index in range(count)]


@pytest.mark.parametrize("count", [1, 2, 3, 5, 8])
def test_full_pipeline_passes_with_real_powerpoint(tmp_path: Path, count: int) -> None:
    keys = tuple(f"env{index}" for index in range(count))
    config = make_config(keys, collection={"monthsBack": 11})
    data = dict(config.raw)
    if count == 8:
        for environment, label in zip(data["environments"], long_labels(count)):
            environment["label"] = label
    workspace = tmp_path / "ws"
    workspace.mkdir()
    (workspace / "brief-report.config.json").write_text(json.dumps(data), encoding="utf-8")

    months = tuple(f"2026-{month:02d}" for month in range(1, 13))
    services = {
        "Virtual Machines": [100.0 + index * 5 for index in range(12)],
        "Storage": [50.0] * 12,
        "Azure Firewall": [30.0 + index for index in range(12)],
        "Virtual WAN": [20.0] * 12,
        "ExpressRoute": [15.0] * 12,
        "Log Analytics": [10.0] * 12,
        "Backup": [5.0] * 12,
    }
    write_run(workspace / "runs" / "20261208", config, months=months, services=services, window={"from": "2026-01-01", "toExclusive": "2026-12-09"})

    common = ["--workspace", str(workspace), "--as-of", "2026-12-08"]
    analyze = run_script("analyze_azure_usage.py", *common)
    assert analyze.returncode == 0, analyze.stderr
    build = run_script("build_report.py", *common)
    assert build.returncode == 0, build.stdout + build.stderr
    assert "Verification: PASS" in build.stdout

    run_dir = workspace / "runs" / "20261208"
    verified = run_script("verify_report.py", *common)
    assert verified.returncode == 0, verified.stdout
    pdf = run_dir / "Azure-Brief-20261208.pdf"
    assert pdf.exists() and pdf.stat().st_size > 0
    assert not list(run_dir.rglob("*.new")) and not list(run_dir.rglob("*.prev"))

    render_dir = os.environ.get("BRIEF_E2E_RENDER_DIR")
    if render_dir:
        Path(render_dir).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(pdf, Path(render_dir) / f"env{count}.pdf")
