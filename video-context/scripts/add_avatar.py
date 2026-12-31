"""Generate SadTalker avatar clips for every narration in <project>/audio/
and composite the final mp4 with avatar in bottom-right corner.

Prereqs (see references/avatar.md):
  - <project>/avatar/SadTalker/ cloned
  - <project>/avatar/venv/ Python 3.10 + torch cu121 + deps
  - <project>/avatar/SadTalker/checkpoints/ populated
  - ffmpeg + ffprobe in PATH

Usage:
    python add_avatar.py --project <build-root> --face <approved-face>
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import tempfile
import wave
import subprocess
from pathlib import Path


def run(cmd, **kw):
    print(">>", " ".join(str(c) for c in cmd))
    return subprocess.run(cmd, check=True, **kw)


def generate_avatar_clip(py: Path, sadtalker: Path, face: Path, audio: Path, out_dir: Path,
                         size: int = 256, enhancer: str | None = None) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    final_clip = out_dir / f"{audio.stem}.mp4"
    with tempfile.TemporaryDirectory(dir=out_dir) as temp:
        cmd = [
            str(py), "inference.py", "--driven_audio", str(audio), "--source_image", str(face),
            "--result_dir", temp, "--still", "--preprocess", "full", "--size", str(size),
        ]
        if enhancer:
            cmd += ["--enhancer", enhancer]
        run(cmd, cwd=sadtalker)
        candidates = list(Path(temp).glob("*.mp4"))
        if len(candidates) != 1:
            raise RuntimeError("Expected one new avatar clip")
        candidates[0].rename(final_clip)
    return final_clip


def checksum(path):
    value = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def scene_inputs(project):
    """Bind the avatar to the same cut and numerically ordered, padded takes."""
    folder = project / "audio"
    timing = project / "output" / "timeline.json"
    if not timing.exists():
        # Existing MP3-only projects predate the timing sidecar.
        paths = list(folder.glob("audio_*.mp3"))
        if not paths or any(folder.glob("audio_*.wav")):
            raise ValueError("Missing or ambiguous legacy audio. Check the reviewed build.")
        paths.sort(key=lambda p: int(p.stem.split("_")[-1]))
        if [p.name for p in paths] != [f"audio_{i:02d}.mp3" for i in range(len(paths))]:
            raise ValueError("Check legacy narration order")
        print("Legacy audio: manually confirm the take list and final sync.")
        return [(p, None) for p in paths]
    data = json.loads(timing.read_text(encoding="utf-8"))
    if data["fps"] != 30 or data["video_sha256"] != checksum(project / "output" / "final.mp4"):
        raise ValueError("Mismatched base video")
    pairs = []
    start = 0
    for i, row in enumerate(data["scenes"]):
        wav = folder / f"audio_{i:02d}.wav"
        frames = row["frames"]
        if (row["audio"] != wav.name or row["sha256"] != checksum(wav)
                or row["start_frame"] != start or type(frames) is not int or frames <= 0):
            raise ValueError(f"Stale narration at scene {i}")
        with wave.open(str(wav), "rb") as take:
            if ((take.getnchannels(), take.getsampwidth(), take.getframerate()) != (1, 2, 24000)
                    or take.getnframes() != frames * 800):
                raise ValueError(f"Audio duration or format disagrees at scene {i}")
        start += frames
        pairs.append((wav, frames))
    if not pairs:
        raise ValueError("Empty timeline")
    return pairs


def concat_clips(clips, out):
    # File names here are generated locally. Keep each expression aligned to its cut.
    entries = []
    for i, (clip, frames) in enumerate(clips):
        if frames is not None:
            aligned = out.parent / f"aligned_{i:02d}.mp4"
            run(["ffmpeg", "-v", "error", "-n", "-i", str(clip), "-an", "-vf",
                 f"fps=30,tpad=stop_mode=clone:stop={frames}", "-frames:v", str(frames),
                 "-c:v", "libx264", "-pix_fmt", "yuv420p", str(aligned)])
            clip = aligned
        entries.append(f"file '{clip.name}'")
        if frames is not None:
            entries.append(f"duration {frames / 30:.9f}")
    listing = out.parent / "_avatar_list.txt"
    listing.write_text("\n".join(entries) + "\n", encoding="ascii")
    run(["ffmpeg", "-v", "error", "-n", "-f", "concat", "-safe", "1", "-i", str(listing),
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", "-an", str(out)])


def overlay_square(base: Path, avatar: Path, out: Path, size: int = 360, margin: int = 48) -> None:
    run([
        "ffmpeg", "-n", "-i", str(base), "-i", str(avatar),
        "-filter_complex",
        f"[1:v]scale={size}:-1[av];[0:v][av]overlay=W-w-{margin}:H-h-{margin}:eof_action=repeat[v]",
        "-map", "[v]", "-map", "0:a",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "copy",
        str(out),
    ])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True, type=Path)
    ap.add_argument("--face", type=Path, default=None,
                    help="顔画像。省略時は <project>/avatar/input/face.jpg")
    ap.add_argument("--size", type=int, default=256, choices=[256, 512])
    ap.add_argument("--enhancer", default=None, help="例: gfpgan (512 推奨)")
    ap.add_argument("--ffmpeg-dir", default=None,
                    help="ffmpeg/ffprobe を含むディレクトリ。未指定なら PATH に依存")
    args = ap.parse_args()

    project: Path = args.project.resolve()
    avatar_root = project / "avatar"
    sadtalker = avatar_root / "SadTalker"
    py = avatar_root / "venv" / "Scripts" / "python.exe"
    face = (args.face or (avatar_root / "input" / "face.jpg")).resolve()
    audio_dir = project / "audio"
    clips_dir = avatar_root / "clips"
    base_mp4 = project / "output" / "final.mp4"
    out_mp4 = project / "output" / "final_with_avatar.mp4"

    for p in (sadtalker, py, face, audio_dir, base_mp4):
        if not p.exists():
            raise SystemExit(f"missing: {p}")

    if args.ffmpeg_dir:
        os.environ["PATH"] = args.ffmpeg_dir + os.pathsep + os.environ["PATH"]

    if os.path.lexists(out_mp4) or os.path.lexists(clips_dir):
        raise SystemExit("Preserve previous avatar output. Choose a fresh build root.")
    inputs = scene_inputs(project)
    clips_dir.mkdir()
    clips = []
    for audio, frames in inputs:
        clip = generate_avatar_clip(py, sadtalker, face, audio, clips_dir,
                                    size=args.size, enhancer=args.enhancer)
        clips.append((clip, frames))
    concat = clips_dir / "_avatar_full.mp4"
    concat_clips(clips, concat)
    (clips_dir / "source.json").write_text(json.dumps(
        dict(base=checksum(base_mp4), overlay=checksum(concat))), encoding="utf-8")
    overlay_square(base_mp4, concat, out_mp4)
    print(f"[ok] wrote {out_mp4}")


if __name__ == "__main__":
    main()
