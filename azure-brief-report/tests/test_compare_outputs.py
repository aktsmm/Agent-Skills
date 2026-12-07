"""Tests for compare_outputs.py using small synthetic deliverables."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from pptx import Presentation
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls
from pptx.util import Inches

SKILL_ROOT = Path(__file__).resolve().parents[1]
COMPARE = SKILL_ROOT / "scripts" / "compare_outputs.py"
TEMPLATE = SKILL_ROOT / "assets" / "template.pptx.dat"


def run_compare(baseline: Path, candidate: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(COMPARE), "--baseline", str(baseline), "--candidate", str(candidate), *extra],
        capture_output=True, text=True, encoding="utf-8",
    )


def set_notes(slide, text: str) -> None:
    notes_slide = slide.notes_slide
    if notes_slide.notes_text_frame is None:
        body = parse_xml(
            f"""<p:sp {nsdecls('p', 'a')}>
                <p:nvSpPr><p:cNvPr id="2" name="Notes Placeholder 1"/><p:cNvSpPr txBox="1"/>
                <p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr>
                <p:spPr/><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:t>x</a:t></a:r></a:p></p:txBody>
            </p:sp>"""
        )
        notes_slide._element.cSld.spTree.append(body)
    notes_slide.notes_text_frame.text = text


def write_deck(path: Path, title: str, note: str, left: float = 1.0) -> None:
    presentation = Presentation(str(TEMPLATE))
    slide = presentation.slides.add_slide(presentation.slide_layouts[6])
    box = slide.shapes.add_textbox(Inches(left), Inches(1), Inches(4), Inches(1))
    box.text_frame.text = title
    set_notes(slide, note)
    presentation.save(str(path))


def write_set(root: Path, amount: float = 123.456, markdown: str = "# Report\n", title: str = "Cost", note: str = "note", generated: str = "2000-01-01") -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "report.md").write_text(markdown, encoding="utf-8")
    (root / "summary.json").write_text(json.dumps({"analyzedAtUtc": generated, "total": amount, "count": 3}), encoding="utf-8")
    (root / "report-manifest.json").write_text(json.dumps({"generatedAtUtc": generated, "outputs": {"markdown": "a\\b\\report.md"}, "pdf": {"byteLength": len(generated), "pageCount": 1}}), encoding="utf-8")
    write_deck(root / "deck.pptx", title, note)


def test_identical_sets_pass_even_with_volatile_fields(tmp_path: Path) -> None:
    write_set(tmp_path / "a", generated="2026-01-01")
    write_set(tmp_path / "b", generated="2026-02-02")
    result = run_compare(tmp_path / "a", tmp_path / "b")
    assert result.returncode == 0, result.stdout


def test_small_amount_noise_is_tolerated_but_real_change_fails(tmp_path: Path) -> None:
    write_set(tmp_path / "a", amount=1000.0)
    write_set(tmp_path / "b", amount=1000.0 * (1 + 1e-12))
    assert run_compare(tmp_path / "a", tmp_path / "b").returncode == 0
    write_set(tmp_path / "c", amount=1001.0)
    result = run_compare(tmp_path / "a", tmp_path / "c")
    assert result.returncode == 1 and "total" in result.stdout


def test_markdown_pptx_text_and_notes_changes_are_detected(tmp_path: Path) -> None:
    write_set(tmp_path / "a")
    for name, kwargs, expected in (
        ("md", {"markdown": "# Report changed\n"}, "report.md"),
        ("text", {"title": "Cost changed"}, "deck.pptx"),
        ("note", {"note": "other note"}, "notes"),
    ):
        write_set(tmp_path / name, **kwargs)
        result = run_compare(tmp_path / "a", tmp_path / name)
        assert result.returncode == 1 and expected in result.stdout, (name, result.stdout)


def test_shape_geometry_change_is_detected(tmp_path: Path) -> None:
    write_set(tmp_path / "a")
    write_set(tmp_path / "b")
    write_deck(tmp_path / "b" / "deck.pptx", "Cost", "note", left=2.0)
    assert run_compare(tmp_path / "a", tmp_path / "b").returncode == 1


def test_missing_candidate_file_fails(tmp_path: Path) -> None:
    write_set(tmp_path / "a")
    write_set(tmp_path / "b")
    (tmp_path / "b" / "deck.pptx").unlink()
    assert run_compare(tmp_path / "a", tmp_path / "b").returncode == 1


def test_approved_differences_are_reported_but_do_not_fail(tmp_path: Path) -> None:
    write_set(tmp_path / "a")
    write_set(tmp_path / "b", markdown="# Report changed\n")
    approved = tmp_path / "approved.json"
    approved.write_text(json.dumps({"approved": [{"file": "report.md", "contains": "changed", "reason": "intentional wording change"}], "planned": []}), encoding="utf-8")
    result = run_compare(tmp_path / "a", tmp_path / "b", "--approved", str(approved))
    assert result.returncode == 0 and "0 unapproved" in result.stdout


def test_additive_json_keys_only_pass_when_allowed(tmp_path: Path) -> None:
    write_set(tmp_path / "a")
    write_set(tmp_path / "b")
    summary = json.loads((tmp_path / "b" / "summary.json").read_text(encoding="utf-8"))
    summary["extra"] = 1
    (tmp_path / "b" / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    assert run_compare(tmp_path / "a", tmp_path / "b").returncode == 1
    assert run_compare(tmp_path / "a", tmp_path / "b", "--allow-additive-keys").returncode == 0
