"""Tests for scan_leaks.py. Customer-like identifiers are generated at runtime, never written here."""

from __future__ import annotations

import json
import subprocess
import sys
import uuid
import zipfile
from pathlib import Path

import pytest

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCAN = SKILL_ROOT / "scripts" / "scan_leaks.py"
TEMPLATE = SKILL_ROOT / "assets" / "template.pptx.dat"


def run_scan(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCAN), *arguments], capture_output=True, text=True, encoding="utf-8")


@pytest.fixture()
def terms_file(tmp_path: Path) -> Path:
    path = tmp_path / "terms.txt"
    path.write_text("# test terms\nZZ-Customer-Marker\n", encoding="utf-8")
    return path


def make_skill(tmp_path: Path, files: dict[str, str]) -> Path:
    root = tmp_path / "skill"
    for relative, text in files.items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    return root


def test_clean_tree_passes(tmp_path: Path, terms_file: Path) -> None:
    root = make_skill(tmp_path, {"SKILL.md": "# generic skill\nPlaceholder 11111111-1111-1111-1111-111111111111\n"})
    result = run_scan("--root", str(root), "--terms-file", str(terms_file), "--require-terms")
    assert result.returncode == 0, result.stdout


def test_shipped_skill_passes_without_customer_terms(tmp_path: Path) -> None:
    unrelated = tmp_path / "shipped-terms.txt"
    unrelated.write_text(uuid.uuid4().hex + "\n", encoding="utf-8")
    result = run_scan("--terms-file", str(unrelated), "--require-terms")
    assert result.returncode == 0, result.stdout


def test_customer_term_is_detected_without_echoing_it(tmp_path: Path, terms_file: Path) -> None:
    root = make_skill(tmp_path, {"references/notes.md": "report for ZZ-Customer-Marker team\n"})
    result = run_scan("--root", str(root), "--terms-file", str(terms_file), "--require-terms")
    assert result.returncode == 1
    assert "customer-term" in result.stdout and "ZZ-Customer-Marker" not in result.stdout


def test_real_guid_is_detected_and_placeholder_is_not(tmp_path: Path, terms_file: Path) -> None:
    real = str(uuid.uuid4())
    root = make_skill(tmp_path, {"assets/config.json": json.dumps({"id": real})})
    result = run_scan("--root", str(root), "--terms-file", str(terms_file), "--require-terms")
    assert result.returncode == 1 and "real-guid" in result.stdout and real not in result.stdout


@pytest.mark.parametrize(
    "fragment",
    ["C:" + "\\Users\\someone\\file.txt", "OneDrive" + " - Contoso", "person@" + "corp.microsoft.com", "contoso-microsoftapc" + "." + "share" + "point.com"],
)
def test_environment_patterns_are_detected(tmp_path: Path, terms_file: Path, fragment: str) -> None:
    root = make_skill(tmp_path, {"scripts/tool.py": f"PATH = r'{fragment}'\n"})
    result = run_scan("--root", str(root), "--terms-file", str(terms_file), "--require-terms")
    assert result.returncode == 1, result.stdout


def test_pattern_definition_file_is_exempt_from_patterns_but_not_terms(tmp_path: Path, terms_file: Path) -> None:
    definition = "scripts/briefkit/forbidden_patterns.py"
    root = make_skill(tmp_path, {definition: "SAMPLE = '" + "C:" + "\\\\Users\\\\x'\n"})
    assert run_scan("--root", str(root), "--terms-file", str(terms_file), "--require-terms").returncode == 0
    (root / definition).write_text("# ZZ-Customer-Marker\n", encoding="utf-8")
    assert run_scan("--root", str(root), "--terms-file", str(terms_file), "--require-terms").returncode == 1


def test_missing_or_empty_terms_fail_closed(tmp_path: Path) -> None:
    root = make_skill(tmp_path, {"SKILL.md": "# generic\n"})
    missing = run_scan("--root", str(root), "--terms-file", str(tmp_path / "absent.txt"), "--require-terms")
    assert missing.returncode == 1 and "terms-missing" in missing.stdout
    empty = tmp_path / "empty.txt"
    empty.write_text("# only a comment\n", encoding="utf-8")
    assert run_scan("--root", str(root), "--terms-file", str(empty), "--require-terms").returncode == 1


def test_config_identifiers_are_treated_as_terms(tmp_path: Path, terms_file: Path) -> None:
    tenant = str(uuid.uuid4())
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"customer": {"displayName": "ZZ-Display"}, "environments": [{"tenantId": tenant, "subscriptionId": str(uuid.uuid4())}]}), encoding="utf-8")
    root = make_skill(tmp_path, {"references/x.md": "name ZZ-Display\n"})
    result = run_scan("--root", str(root), "--terms-file", str(terms_file), "--config", str(config), "--require-terms")
    assert result.returncode == 1 and "customer-term" in result.stdout


@pytest.mark.parametrize("artifact", ["scripts/__pycache__/x.cpython-312.pyc", "tests/raw/cost.json", "summary.json", ".skill-meta.json"])
def test_excluded_artifacts_fail(tmp_path: Path, terms_file: Path, artifact: str) -> None:
    root = make_skill(tmp_path, {artifact: "{}"})
    result = run_scan("--root", str(root), "--terms-file", str(terms_file), "--require-terms")
    assert result.returncode == 1 and "excluded-artifact" in result.stdout


def test_shipped_template_has_no_slides_and_neutral_author() -> None:
    with zipfile.ZipFile(TEMPLATE) as archive:
        names = archive.namelist()
        assert not [name for name in names if name.startswith(("ppt/slides/", "ppt/notesSlides/"))]
        core = archive.read("docProps/core.xml").decode("utf-8")
    assert "<dc:creator>azure-brief-report</dc:creator>" in core


def test_pptx_with_slide_or_foreign_author_fails(tmp_path: Path, terms_file: Path) -> None:
    root = tmp_path / "skill"
    (root / "assets").mkdir(parents=True)
    tampered = root / "assets" / "template.pptx.dat"
    with zipfile.ZipFile(TEMPLATE) as source, zipfile.ZipFile(tampered, "w") as target:
        for name in source.namelist():
            data = source.read(name)
            if name == "docProps/core.xml":
                data = data.replace(b"azure-brief-report", b"Some Person")
            target.writestr(name, data)
        target.writestr("ppt/slides/slide1.xml", "<p:sld/>")
    result = run_scan("--root", str(root), "--terms-file", str(terms_file), "--require-terms")
    assert result.returncode == 1
    assert "pptx-contains-slides" in result.stdout and "pptx-author" in result.stdout


def test_staged_mode_rejects_paths_outside_allowlist(tmp_path: Path, terms_file: Path) -> None:
    repo = tmp_path / "repo"
    skill = repo / ".github" / "skills" / "demo"
    skill.mkdir(parents=True)
    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, check=True)  # noqa: E731
    git("init", "-q")
    (skill / "SKILL.md").write_text("# demo\n", encoding="utf-8")
    (repo / "stray.txt").write_text("x\n", encoding="utf-8")
    git("add", "-A")
    result = run_scan("--root", str(skill), "--staged", "--repo", str(repo), "--terms-file", str(terms_file), "--require-terms")
    assert result.returncode == 1 and "path-not-allowed" in result.stdout
    ok = run_scan("--root", str(skill), "--staged", "--repo", str(repo), "--allow-path", "stray.txt", "--terms-file", str(terms_file), "--require-terms")
    assert ok.returncode == 0, ok.stdout
