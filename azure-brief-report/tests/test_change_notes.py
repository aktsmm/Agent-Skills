"""Tests for change-notes validation and the speakerNote behavior."""

from __future__ import annotations

import copy
import json
from datetime import date
from pathlib import Path

import pytest

from briefkit import strings_ja as S
from briefkit.change_notes import ChangeNotesError, load_change_notes, validate_change_notes
from briefkit.model import build_insights
from briefkit.pptx_out import build_presentation
from briefkit.rules import load_ruleset
from briefkit.summarize import build_summary
from synthetic import make_config, write_run

EXAMPLE = Path(__file__).resolve().parents[1] / "assets" / "change-notes.example.json"


def example() -> dict:
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def test_the_shipped_example_is_valid() -> None:
    assert validate_change_notes(example())["title"]


INVALID = {
    "unknown key": lambda d: d.update(surprise=1),
    "missing title": lambda d: d.pop("title"),
    "empty caveat": lambda d: d.update(caveat=" "),
    "no evidence": lambda d: d.update(evidence=[]),
    "too much evidence": lambda d: d.update(evidence=["x"] * 6),
    "non-string evidence": lambda d: d.update(evidence=[1]),
    "no confirmations": lambda d: d.update(confirmations=[]),
    "long title": lambda d: d.update(title="t" * 61),
    "long evidence item": lambda d: d.update(evidence=["e" * 201]),
    "long speaker note": lambda d: d.update(speakerNote="n" * 501),
    "speaker note not text": lambda d: d.update(speakerNote=5),
    "internal command": lambda d: d.update(caveat="run az login first"),
    "user path": lambda d: d.update(evidence=["see C:" + "\\Users\\someone\\file"]),
}


@pytest.mark.parametrize("name", sorted(INVALID))
def test_invalid_change_notes_are_rejected(name: str) -> None:
    data = copy.deepcopy(example())
    INVALID[name](data)
    with pytest.raises(ChangeNotesError):
        validate_change_notes(data)


def test_customer_specific_forbidden_terms_are_rejected() -> None:
    data = example()
    data["evidence"] = ["Mentions ZZ-Internal-Marker here"]
    with pytest.raises(ChangeNotesError):
        validate_change_notes(data, ("zz-internal-marker",))


def test_loading_reports_missing_and_broken_files(tmp_path: Path) -> None:
    assert load_change_notes(tmp_path) is None
    (tmp_path / "change-notes.json").write_text("{", encoding="utf-8")
    with pytest.raises(ChangeNotesError):
        load_change_notes(tmp_path)


def services_note(tmp_path: Path, notes: dict | None) -> str:
    config = make_config()
    run_dir = write_run(tmp_path / "run", config)
    summary = build_summary(run_dir, config)
    insights = build_insights(summary, config, date(2026, 12, 7), load_ruleset(config))
    count, speaker_notes = build_presentation(config, insights, date(2026, 12, 8), notes, tmp_path / "deck.pptx")
    return speaker_notes[3]


def test_unrelated_notes_do_not_add_any_hardcoded_sentence(tmp_path: Path) -> None:
    unrelated = {"title": "Network latency", "evidence": ["Latency rose."], "confirmations": ["Check peering."], "caveat": "Unconfirmed."}
    assert services_note(tmp_path, unrelated) == S.SERVICES_NOTE
    assert services_note(tmp_path, None) == S.SERVICES_NOTE


def test_speaker_note_is_appended_exactly_once(tmp_path: Path) -> None:
    notes = {**example(), "speakerNote": "Extra explanation."}
    assert services_note(tmp_path, notes) == S.SERVICES_NOTE + " Extra explanation."
