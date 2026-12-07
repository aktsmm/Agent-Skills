"""Optional per-run notes explaining a cost change (change-notes.json in the run directory)."""

from __future__ import annotations

import json
from pathlib import Path

from .forbidden_patterns import find_deliverable_hits

ALLOWED_KEYS = {"title", "evidence", "confirmations", "caveat", "speakerNote"}
LIMITS = {"title": 60, "evidence": 200, "confirmations": 120, "caveat": 120, "speakerNote": 500}
ITEM_COUNTS = {"evidence": (1, 5), "confirmations": (1, 4)}


class ChangeNotesError(ValueError):
    """change-notes.json does not follow the schema or is not customer-safe."""


def validate_change_notes(data, forbidden_terms: tuple[str, ...] = ()) -> dict:
    if not isinstance(data, dict):
        raise ChangeNotesError("change-notes.json must contain an object.")
    unknown = set(data) - ALLOWED_KEYS
    if unknown:
        raise ChangeNotesError(f"Unknown change-notes keys: {sorted(unknown)}.")
    for key in ("title", "caveat"):
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ChangeNotesError(f"{key} must be a non-empty string.")
    if "speakerNote" in data and not isinstance(data["speakerNote"], str):
        raise ChangeNotesError("speakerNote must be a string.")
    for key, (minimum, maximum) in ITEM_COUNTS.items():
        items = data.get(key)
        if not (isinstance(items, list) and minimum <= len(items) <= maximum and all(isinstance(item, str) and item.strip() for item in items)):
            raise ChangeNotesError(f"{key} must be a list of {minimum} to {maximum} non-empty strings.")
    for key, limit in LIMITS.items():
        values = data.get(key, [])
        for value in values if isinstance(values, list) else [values]:
            if len(value) > limit:
                raise ChangeNotesError(f"{key} text is {len(value)} characters; the limit is {limit}.")
    text = "\n".join(str(item) for value in data.values() for item in (value if isinstance(value, list) else [value]))
    hits = find_deliverable_hits(text) + [term for term in forbidden_terms if term.lower() in text.lower()]
    if hits:
        raise ChangeNotesError("change-notes.json contains text that must not reach a customer deliverable.")
    return data


def load_change_notes(run_dir: Path, forbidden_terms: tuple[str, ...] = ()) -> dict | None:
    path = Path(run_dir) / "change-notes.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ChangeNotesError(f"change-notes.json is not valid JSON: {error}") from error
    return validate_change_notes(data, forbidden_terms)


def change_notes_markdown(notes: dict | None) -> str:
    if not notes:
        return ""
    lines = [f"### {notes['title']}", ""]
    lines += [f"- {item}" for item in notes["evidence"]]
    lines += ["", "確認事項:", ""]
    lines += [f"{index}. {item}" for index, item in enumerate(notes["confirmations"], start=1)]
    lines += ["", notes["caveat"], ""]
    return "\n".join(lines)
