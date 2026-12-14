"""Layout contract tests for one to eight environments (python-pptx only; no PowerPoint needed)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest
from pptx import Presentation

from briefkit.model import build_insights
from briefkit.pptx_out import build_presentation
from briefkit.rules import load_ruleset
from briefkit.summarize import build_summary
from synthetic import make_config, write_run

AS_OF = date(2026, 12, 8)
DATA_AS_OF = date(2026, 12, 7)
EXPECTED_SLIDES = {1: 10, 2: 9, 3: 15, 4: 15, 5: 20, 8: 25}


def build(tmp_path: Path, count: int, notes: dict | None = None, labels: list[str] | None = None):
    keys = tuple(f"e{i}" for i in range(count))
    config = make_config(keys)
    if labels:
        config = make_config(keys)
        data = dict(config.raw)
        for environment, label in zip(data["environments"], labels):
            environment["label"] = label
        from briefkit.config import parse_config

        config = parse_config(data)
    run_dir = write_run(tmp_path / f"run{count}", config)
    summary = build_summary(run_dir, config)
    insights = build_insights(summary, config, DATA_AS_OF, load_ruleset(config))
    output = tmp_path / f"deck{count}.pptx"
    slide_count, speaker_notes = build_presentation(config, insights, AS_OF, notes, output)
    return Presentation(str(output)), slide_count, speaker_notes, insights


def slide_texts(slide) -> list[str]:
    texts = []
    for shape in slide.shapes:
        if shape.has_text_frame and shape.text_frame.text:
            texts.append(shape.text_frame.text)
        if getattr(shape, "has_table", False) and shape.has_table:
            texts.extend(cell.text for row in shape.table.rows for cell in row.cells)
    return texts


@pytest.mark.parametrize("count", sorted(EXPECTED_SLIDES))
def test_slide_count_numbering_and_notes_follow_the_environment_count(tmp_path: Path, count: int) -> None:
    presentation, slide_count, notes, _ = build(tmp_path, count)
    assert slide_count == EXPECTED_SLIDES[count] == len(presentation.slides) == len(notes)
    assert all(notes)
    for index, slide in enumerate(presentation.slides, start=1):
        if index > 1:
            assert str(index) in slide_texts(slide), f"slide {index} lacks its number"


@pytest.mark.parametrize("count", [3, 5, 8])
def test_many_environments_are_paged_two_per_slide(tmp_path: Path, count: int) -> None:
    presentation, _, _, insights = build(tmp_path, count)
    pages = (count + 1) // 2
    titles = [texts[0] for texts in (slide_texts(slide) for slide in presentation.slides) if texts]
    for category_title in ("セキュリティ", "信頼性・可用性"):
        paged = [title for title in titles if title.startswith(category_title)]
        assert paged == [f"{category_title} ({page}/{pages})" for page in range(1, pages + 1)]
    all_text = " ".join(" ".join(slide_texts(slide)) for slide in presentation.slides)
    assert all(env.label in all_text for env in insights.envs)
    assert "ランレート比較" in all_text


def test_single_environment_has_no_total_column_and_full_width_tables(tmp_path: Path) -> None:
    presentation, _, _, _ = build(tmp_path, 1)
    summary_table = next(shape for shape in presentation.slides[1].shapes if getattr(shape, "has_table", False) and shape.has_table)
    assert [cell.text for cell in summary_table.table.rows[0].cells] == ["項目", "Env 1"]
    security = next(slide for slide in presentation.slides if slide_texts(slide) and slide_texts(slide)[0] == "セキュリティ")
    tables = [shape for shape in security.shapes if getattr(shape, "has_table", False) and shape.has_table]
    assert len(tables) == 1 and tables[0].width == 12.3 * 914400


def test_two_environments_keep_the_side_by_side_layout(tmp_path: Path) -> None:
    presentation, _, _, _ = build(tmp_path, 2)
    security = next(slide for slide in presentation.slides if slide_texts(slide) and slide_texts(slide)[0] == "セキュリティ")
    tables = sorted((shape for shape in security.shapes if getattr(shape, "has_table", False) and shape.has_table), key=lambda shape: shape.left)
    assert len(tables) == 2 and tables[0].left < tables[1].left


def test_change_notes_card_appears_only_on_the_first_services_page(tmp_path: Path) -> None:
    notes = {"title": "NOTE-TITLE", "evidence": ["e"], "confirmations": ["c"], "caveat": "x"}
    presentation, _, speaker_notes, _ = build(tmp_path, 5, notes)
    with_title = [index for index, slide in enumerate(presentation.slides) if "NOTE-TITLE" in " ".join(slide_texts(slide))]
    assert len(with_title) == 1
    services = [index for index, slide in enumerate(presentation.slides) if slide_texts(slide) and "の主なサービス" in slide_texts(slide)[0]]
    assert with_title == [services[0]]


def test_other_high_row_shows_on_the_priority_slide_when_enabled(tmp_path: Path) -> None:
    config = make_config(("a", "b"))
    run_dir = write_run(tmp_path / "run", config)
    raw = run_dir / "raw"
    for environment in config.environments:
        path = raw / f"advisor-{environment.key}-security.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["value"].extend({"properties": {"impact": "High", "shortDescription": {"problem": "Unmapped critical finding"}, "impactedValue": f"r{i}"}} for i in range(4))
        path.write_text(json.dumps(payload), encoding="utf-8")
    summary = build_summary(run_dir, config)
    insights = build_insights(summary, config, DATA_AS_OF, load_ruleset(config))
    output = tmp_path / "deck.pptx"
    build_presentation(config, insights, AS_OF, None, output)
    presentation = Presentation(str(output))
    assert "Unmapped critical finding" in " ".join(slide_texts(presentation.slides[-1]))


def test_zero_recommendation_category_renders_explicit_empty_row(tmp_path: Path) -> None:
    config = make_config(("a", "b"))
    run_dir = write_run(tmp_path / "run", config)
    opex_path = run_dir / "raw" / "advisor-a-opex.json"
    opex_path.write_text(json.dumps({"value": []}), encoding="utf-8")
    summary = build_summary(run_dir, config)
    insights = build_insights(summary, config, DATA_AS_OF, load_ruleset(config))
    output = tmp_path / "deck.pptx"
    build_presentation(config, insights, AS_OF, None, output)
    presentation = Presentation(str(output))
    opex_slides = [slide for slide in presentation.slides if slide_texts(slide) and "オペレーショナルエクセレンス" in slide_texts(slide)[0]]
    assert len(opex_slides) == 1
    tables = [
        [[cell.text.strip() for cell in row.cells] for row in shape.table.rows]
        for shape in opex_slides[0].shapes
        if shape.has_table
    ]
    assert len(tables) == 2
    assert tables[0][1] == ["推奨なし（取得済み）", "0件", "0件"]
    assert len(tables[1]) >= 2
    assert any(row[1].endswith("件") and row[1] != "0件" for row in tables[1][1:])
    assert all(row[0] not in {"推奨なし（取得済み）", "推奨なし（未検証・要再収集）"} for row in tables[1][1:])


def test_zero_recommendation_reused_run_without_advisor_pages_marks_unverified(tmp_path: Path) -> None:
    config = make_config(("a",))
    run_dir = write_run(tmp_path / "run", config)
    manifest_path = run_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["environments"]["a"].pop("advisorPages", None)
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    (run_dir / "raw" / "advisor-a-opex.json").write_text(json.dumps({"value": []}), encoding="utf-8")
    summary = build_summary(run_dir, config)
    insights = build_insights(summary, config, DATA_AS_OF, load_ruleset(config))
    output = tmp_path / "deck.pptx"
    build_presentation(config, insights, AS_OF, None, output)
    presentation = Presentation(str(output))
    opex_slides = [slide for slide in presentation.slides if slide_texts(slide) and "オペレーショナルエクセレンス" in slide_texts(slide)[0]]
    assert len(opex_slides) == 1
    tables = [
        [[cell.text.strip() for cell in row.cells] for row in shape.table.rows]
        for shape in opex_slides[0].shapes
        if shape.has_table
    ]
    assert tables[0][1] == ["推奨なし（未検証・要再収集）", "0件", "0件"]


def test_unverified_zero_cost_suppresses_no_candidate_claim(tmp_path: Path) -> None:
    config = make_config(("a",))
    run_dir = write_run(tmp_path / "run", config)
    manifest_path = run_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["environments"]["a"].pop("advisorPages", None)
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    (run_dir / "raw" / "advisor-a-cost.json").write_text(json.dumps({"value": []}), encoding="utf-8")
    summary = build_summary(run_dir, config)
    insights = build_insights(summary, config, DATA_AS_OF, load_ruleset(config))
    output = tmp_path / "deck.pptx"
    build_presentation(config, insights, AS_OF, None, output)
    presentation = Presentation(str(output))
    cost_slides = [slide for slide in presentation.slides if slide_texts(slide) and "コスト最適化" in slide_texts(slide)[0]]
    assert len(cost_slides) == 1
    body = " ".join(slide_texts(cost_slides[0]))
    assert "現時点では停止・サイズ変更候補なし" not in body
    assert "再収集後に確認" in body
