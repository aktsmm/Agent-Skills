"""Tests for the staged all-or-nothing publication (briefkit.publish)."""

from __future__ import annotations

from pathlib import Path

import pytest

from briefkit.publish import PublishError, publish, recover_interrupted


def stage(tmp_path: Path, content: dict[str, str]) -> dict[Path, Path]:
    staging = tmp_path / "staging"
    run_dir = tmp_path / "run"
    staging.mkdir()
    run_dir.mkdir()
    files = {}
    for name, text in content.items():
        (staging / name).write_text(text, encoding="utf-8")
        files[staging / name] = run_dir / name
    return files


def snapshot(directory: Path) -> dict[str, str]:
    return {path.relative_to(directory).as_posix(): path.read_text(encoding="utf-8") for path in sorted(directory.rglob("*")) if path.is_file() and ".superseded" not in path.parts}


def test_publish_places_new_files_and_archives_replaced_ones(tmp_path: Path) -> None:
    files = stage(tmp_path, {"a.md": "new a", "b.md": "new b"})
    run_dir = tmp_path / "run"
    (run_dir / "a.md").write_text("old a", encoding="utf-8")
    publish(files, run_dir)
    assert snapshot(run_dir) == {"a.md": "new a", "b.md": "new b"}
    archived = list((run_dir / ".superseded").rglob("a.md"))
    assert len(archived) == 1 and archived[0].read_text(encoding="utf-8") == "old a"
    assert not list(run_dir.rglob("*.new")) and not list(run_dir.rglob("*.prev"))


@pytest.mark.parametrize("stage_name", ["after-copy", "before-backup", "before-place"])
@pytest.mark.parametrize("failing_index", [0, 1])
def test_failure_at_any_stage_restores_the_previous_state(tmp_path: Path, stage_name: str, failing_index: int) -> None:
    files = stage(tmp_path, {"a.md": "new a", "b.md": "new b"})
    run_dir = tmp_path / "run"
    (run_dir / "a.md").write_text("old a", encoding="utf-8")
    before = snapshot(run_dir)

    def hook(name: str, index: int) -> None:
        if name == stage_name and index == failing_index:
            raise OSError("injected failure")

    with pytest.raises(PublishError):
        publish(files, run_dir, hook)
    assert snapshot(run_dir) == before
    assert not list(run_dir.rglob("*.new")) and not list(run_dir.rglob("*.prev"))


def test_hash_mismatch_aborts_without_touching_destinations(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    files = stage(tmp_path, {"a.md": "new a"})
    run_dir = tmp_path / "run"
    (run_dir / "a.md").write_text("old a", encoding="utf-8")
    import briefkit.publish as module

    original = module.sha256_file
    monkeypatch.setattr(module, "sha256_file", lambda path: "x" if str(path).endswith(".new") else original(path))
    with pytest.raises(PublishError):
        publish(files, run_dir)
    assert snapshot(run_dir) == {"a.md": "old a"}
    assert not list(run_dir.rglob("*.new"))


def test_nested_destination_directories_are_created(tmp_path: Path) -> None:
    staging = tmp_path / "staging" / "validation"
    staging.mkdir(parents=True)
    (staging / "v.json").write_text("{}", encoding="utf-8")
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    publish({staging / "v.json": run_dir / "validation" / "v.json"}, run_dir)
    assert (run_dir / "validation" / "v.json").read_text(encoding="utf-8") == "{}"


class Killed(BaseException):
    """Simulates a process that dies without running any cleanup."""


@pytest.mark.parametrize("stage_name, index", [("before-backup", 1), ("before-place", 0), ("before-place", 1)])
def test_interrupted_publication_is_rolled_back_by_the_next_publish(tmp_path: Path, stage_name: str, index: int) -> None:
    files = stage(tmp_path, {"a.md": "new a", "b.md": "new b"})
    run_dir = tmp_path / "run"
    (run_dir / "a.md").write_text("old a", encoding="utf-8")

    def hook(name: str, position: int) -> None:
        if name == stage_name and position == index:
            raise Killed()

    with pytest.raises(Killed):
        publish(files, run_dir, hook)
    assert (run_dir / ".publish-journal.json").exists()
    assert recover_interrupted(run_dir) == "rolled back an interrupted publication"
    assert snapshot(run_dir) == {"a.md": "old a"}
    assert not list(run_dir.rglob("*.new")) and not list(run_dir.rglob("*.prev")) and not (run_dir / ".publish-journal.json").exists()
    publish(files, run_dir)
    assert snapshot(run_dir) == {"a.md": "new a", "b.md": "new b"}


def test_commit_followed_by_archive_failure_keeps_the_new_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    import briefkit.publish as module

    files = stage(tmp_path, {"a.md": "new a"})
    run_dir = tmp_path / "run"
    (run_dir / "a.md").write_text("old a", encoding="utf-8")
    monkeypatch.setattr(module, "archive_previous", lambda *args: (_ for _ in ()).throw(OSError("disk full")))
    publish(files, run_dir)
    assert (run_dir / "a.md").read_text(encoding="utf-8") == "new a"
    assert "archiving the previous files failed" in capsys.readouterr().err
    monkeypatch.undo()
    assert recover_interrupted(run_dir) == "finished archiving a committed publication"
    assert not list(run_dir.rglob("*.prev")) and (run_dir / "a.md").read_text(encoding="utf-8") == "new a"
    assert [path.read_text(encoding="utf-8") for path in (run_dir / ".superseded").rglob("a.md")] == ["old a"]
