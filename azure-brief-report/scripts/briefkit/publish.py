"""Recoverable publication of staged deliverables into the run directory.

Every file is first copied next to its destination as <name>.new and hash-checked. A journal is then
written, existing files are renamed to <name>.prev and the new files renamed into place; the journal
is marked committed after the last rename. A failure before the commit rolls back to the previous
state. If the process dies midway, the next publish (or recover_interrupted) reads the journal and
either rolls back or finishes archiving. Readers can briefly see a mixed set during the renames, so
publish only while nobody is distributing the run. Replaced files are archived under
<run_dir>/.superseded/<UTC time>/.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

Hook = Callable[[str, int], None]
JOURNAL_NAME = ".publish-journal.json"


class PublishError(RuntimeError):
    """Publication failed and the destination was restored to its previous state."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def new_path(destination: Path) -> Path:
    return destination.with_name(destination.name + ".new")


def prev_path(destination: Path) -> Path:
    return destination.with_name(destination.name + ".prev")


def write_journal(run_dir: Path, phase: str, items: list[dict]) -> None:
    journal = Path(run_dir) / JOURNAL_NAME
    temporary = journal.with_name(journal.name + ".tmp")
    temporary.write_text(json.dumps({"phase": phase, "items": items}), encoding="utf-8")
    os.replace(temporary, journal)


def rollback(run_dir: Path, items: list[dict]) -> None:
    run_dir = Path(run_dir)
    for item in items:
        destination = run_dir / item["destination"]
        backup = prev_path(destination)
        if backup.exists():
            os.replace(backup, destination)
        elif not item["hadPrevious"]:
            destination.unlink(missing_ok=True)
        new_path(destination).unlink(missing_ok=True)


def archive_previous(run_dir: Path, items: list[dict]) -> None:
    run_dir = Path(run_dir)
    archive = run_dir / ".superseded" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    for item in items:
        backup = prev_path(run_dir / item["destination"])
        if backup.exists():
            target = archive / item["destination"]
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(backup, target)


def recover_interrupted(run_dir: Path) -> str | None:
    """Resolve a publication that was interrupted; returns what was done, or None when nothing was pending."""
    run_dir = Path(run_dir)
    journal = run_dir / JOURNAL_NAME
    if not journal.exists():
        return None
    data = json.loads(journal.read_text(encoding="utf-8"))
    if data.get("phase") == "committed":
        archive_previous(run_dir, data["items"])
        action = "finished archiving a committed publication"
    else:
        rollback(run_dir, data["items"])
        action = "rolled back an interrupted publication"
    journal.unlink(missing_ok=True)
    return action


def publish(files: dict[Path, Path], run_dir: Path, hook: Hook | None = None) -> list[Path]:
    """Publish {staged file: destination}; returns the destinations. hook(stage, index) lets tests inject failures."""
    fire = hook or (lambda stage, index: None)
    run_dir = Path(run_dir)
    recover_interrupted(run_dir)
    items = [(Path(source), Path(destination)) for source, destination in files.items()]
    records = [{"destination": str(destination.relative_to(run_dir)), "hadPrevious": destination.exists()} for _, destination in items]
    try:
        for index, (source, destination) in enumerate(items):
            destination.parent.mkdir(parents=True, exist_ok=True)
            temporary = new_path(destination)
            shutil.copyfile(source, temporary)
            if sha256_file(temporary) != sha256_file(source):
                raise PublishError(f"Hash mismatch after copying {destination.name}.")
            fire("after-copy", index)
        write_journal(run_dir, "prepared", records)
        for index, (_, destination) in enumerate(items):
            fire("before-backup", index)
            if destination.exists():
                os.replace(destination, prev_path(destination))
        for index, (_, destination) in enumerate(items):
            fire("before-place", index)
            os.replace(new_path(destination), destination)
        write_journal(run_dir, "committed", records)
    except Exception as error:
        rollback(run_dir, records)
        (run_dir / JOURNAL_NAME).unlink(missing_ok=True)
        raise PublishError(f"Publication failed and was rolled back: {error}") from error

    fire("after-commit", 0)
    try:
        archive_previous(run_dir, records)
        (run_dir / JOURNAL_NAME).unlink(missing_ok=True)
    except OSError as error:
        # The new files are in place; the next publish or recover_interrupted() finishes the archive.
        print(f"publish: archiving the previous files failed ({error}); they stay as .prev until recovery.", file=sys.stderr)
    return [destination for _, destination in items]
