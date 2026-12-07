"""PowerPoint COM helpers: open-file guard and PDF export (Windows, PowerShell, PowerPoint required)."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]


def powershell_executable() -> str:
    command = shutil.which("pwsh") or shutil.which("powershell")
    if command is None:
        raise FileNotFoundError("PowerShell is required for PowerPoint automation.")
    return command


def run_script(script_name: str, *arguments: str) -> subprocess.CompletedProcess[str]:
    script = SCRIPTS_DIR / script_name
    if not script.exists():
        raise FileNotFoundError(f"Helper script is missing: {script}")
    return subprocess.run(
        [powershell_executable(), "-NoLogo", "-NoProfile", "-File", str(script), *arguments],
        text=True, encoding="utf-8", errors="replace", capture_output=True, check=False,
    )


def close_open_presentation(pptx_path: Path) -> None:
    """Fails when the target report is open in PowerPoint, so a locked file is never overwritten."""
    result = run_script("close_open_presentation.ps1", "-PptxPath", str(pptx_path))
    if result.returncode != 0:
        raise RuntimeError(f"Could not close the open PowerPoint: {result.stderr or result.stdout}")


def pdf_page_count(pdf_path: Path) -> int:
    counts = [int(value) for value in re.findall(rb"/Count\s+(\d+)", Path(pdf_path).read_bytes())]
    return max(counts, default=0)


def export_pdf(pptx_path: Path, pdf_path: Path, require_unencrypted: bool) -> dict:
    arguments = ["-PptxPath", str(pptx_path), "-PdfPath", str(pdf_path)]
    if require_unencrypted:
        arguments.append("-RequireUnencrypted")
    result = run_script("export_pdf.ps1", *arguments)
    if result.returncode != 0:
        raise RuntimeError(f"PDF export failed: {result.stderr or result.stdout}")
    try:
        validation = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise RuntimeError(f"PDF export returned invalid validation data: {result.stdout}") from error
    if not isinstance(validation, dict) or "encrypted" not in validation:
        raise RuntimeError(f"PDF export did not return encryption validation: {result.stdout}")
    return validation
