"""Render a slide lesson with optional prepared visuals and one narration clock."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import os
import re
import subprocess
import tempfile
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FPS, HZ = 30, 24000
SAMPLES = HZ // FPS
W, H = 1920, 1080
BG = (15, 23, 42)
ACCENT = (56, 189, 248)
TEXT = (241, 245, 249)
MUTED = (148, 163, 184)

FONT_B = os.environ.get("SLIDE_FONT_BOLD", "BIZ-UDGothicB.ttc")
FONT_R = os.environ.get("SLIDE_FONT_REGULAR", "BIZ-UDGothicR.ttc")


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def draw_wrapped(draw, text, xy, fnt, fill, max_width):
    x, y = xy
    line = ""
    line_h = fnt.size + 12
    for ch in text:
        test = line + ch
        if draw.textlength(test, font=fnt) > max_width and line:
            draw.text((x, y), line, font=fnt, fill=fill)
            y += line_h
            line = ch
        else:
            line = test
    if line:
        draw.text((x, y), line, font=fnt, fill=fill)
        y += line_h
    return y


def render_title(slide, out, page, total):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 24, H], fill=ACCENT)
    d.text((96, 80), slide["source"], font=font(FONT_R, 32), fill=MUTED)
    y = 280
    for line in slide["title"].split("\n"):
        d.text((96, y), line, font=font(FONT_B, 110), fill=TEXT)
        y += 130
    d.text((96, y + 40), slide["subtitle"], font=font(FONT_R, 54), fill=ACCENT)
    d.text((96, H - 80), f"{page}/{total}", font=font(FONT_R, 28), fill=MUTED)
    img.save(out)


def render_content(slide, out, page, total, title_text):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 24, H], fill=ACCENT)
    # Omission preserves the legacy header. An explicit blank suppresses quiz clues.
    if "term" not in slide:
        d.text((96, 60), title_text, font=font(FONT_R, 28), fill=MUTED)
    else:
        term = slide["term"]
        if not isinstance(term, str) or "\n" in term or "\r" in term:
            raise ValueError(f"Slide {page}: term must be a single-line string")
        if term.strip():
            label_font = font(FONT_B, 40)
            left, top, right, bottom = d.textbbox((96, 60), term, font=label_font)
            if left < 24 or right > W - 96 or top < 0 or bottom >= 130:
                raise ValueError(f"Slide {page}: shorten the term to fit the header")
            d.text((96, 60), term, font=label_font, fill=ACCENT)
    d.text((96, 130), slide["heading"], font=font(FONT_B, 76), fill=TEXT)
    d.rectangle([96, 230, 360, 238], fill=ACCENT)
    y = 320
    bf = font(FONT_R, 52)
    for b in slide["bullets"]:
        d.ellipse([100, y + 22, 130, y + 52], fill=ACCENT)
        y = draw_wrapped(d, b, (160, y), bf, TEXT, W - 220) + 30
    d.text((96, H - 80), f"{page}/{total}", font=font(FONT_R, 28), fill=MUTED)
    img.save(out)


def run(*args):
    """Local files only. Do not let a media input open a network protocol."""
    return subprocess.run([FFMPEG, "-nostdin", "-v", "error", "-xerror", "-n",
                           "-protocol_whitelist", "file,pipe", *map(str, args)], check=True)


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            checksum.update(block)
    return checksum.hexdigest()


def stamp(samples):
    seconds, ms = divmod((samples * 1000 + HZ // 2) // HZ, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"


def local_file(folder, name):
    if not isinstance(name, str) or not re.fullmatch(r"[\w.-]+", name):
        raise ValueError("Use a media filename without directories")
    path = folder / name
    if not path.is_file() or path.resolve().parent != folder.resolve():
        raise ValueError(f"Missing or untrusted media: {name}")
    return path


def positive_text(value):
    if not isinstance(value, str) or not value.strip() or "-->" in value or "\x00" in value:
        raise ValueError("Expected a nonempty narration or caption")
    return value.strip()


def read_scenes(root):
    data = json.loads((root / "notes/script.json").read_text(encoding="utf-8-sig"))
    title = positive_text(data["title"])
    intro = title.replace("\n", "、") + "。" + data["subtitle"] + "。"
    cover = {k: data[k] for k in ("title", "source", "subtitle")}
    cover["narration"] = data.get("opening", intro)
    cover["hold"] = data.get("opening_hold")
    rows = [cover, *data["slides"]]
    seen = set()
    for i, row in enumerate(rows):
        key = row.setdefault("scene_id", "cover" if not i else f"slide-{i}")
        if not isinstance(key, str) or not key.strip() or key in seen:
            raise ValueError(f"Invalid or duplicate scene ID at index {i}")
        seen.add(key)
        positive_text(row["narration"])
        hold = row.get("hold")
        if hold is not None and (type(hold) not in (int, float) or not math.isfinite(hold) or hold < 0):
            raise ValueError("hold must be a nonnegative number of seconds")
    return rows


def render(root, rows, folder):
    folder.mkdir()
    media = []
    for i, row in enumerate(rows):
        png = folder / f"slide_{i:02d}.png"
        source = png
        duration = 0
        if not i:
            render_title(row, png, 1, len(rows))
        elif "visual" not in row:
            render_content(row, png, i + 1, len(rows), rows[0]["title"].replace("\n", " / "))
        else:
            source = local_file(root / "visuals", row["visual"])
            if source.resolve().parent.parent != root:
                raise ValueError("Keep approved media inside the project")
            if source.suffix.lower() == ".png":
                with Image.open(source) as still:
                    if still.size != (W, H):
                        raise ValueError("Prepare stills at 1920x1080")
                    still.convert("RGB").save(png)
                source = png
            elif source.suffix.lower() == ".mp4":
                probe = subprocess.check_output(["ffprobe", "-v", "error", "-protocol_whitelist",
                    "file,pipe", "-show_entries", "stream=codec_type,width,height,duration",
                    "-of", "json", str(source)])
                streams = json.loads(probe)["streams"]
                if len(streams) != 1 or streams[0]["codec_type"] != "video":
                    raise ValueError("Use one video track without audio for an insert")
                track = streams[0]
                duration = float(track.get("duration", 0))
                if (track["width"], track["height"]) != (W, H) or not math.isfinite(duration) or duration <= 0:
                    raise ValueError("Use a timed 1920x1080 landscape insert")
                run("-noautorotate", "-i", source, "-frames:v", 1, "-update", 1, png)
            else:
                raise ValueError("visual must be a prepared PNG or silent MP4")
        media.append((source, duration))
    return media


def timed_inputs(folder, rows):
    """Optional scene-audio v1. Validate all text and offsets before encoding."""
    index = folder / "timing.json"
    result = []
    regions = [None] * len(rows)
    if index.exists():
        meta = json.loads(local_file(folder, "timing.json").read_text(encoding="utf-8-sig"))
        regions = meta["scenes"]
        if meta.get("version") != 1 or meta.get("hz") != HZ or len(regions) != len(rows):
            raise ValueError("Wrong timing version, sample rate or scene count")
    for i, (row, region) in enumerate(zip(rows, regions)):
        path = local_file(folder, f"audio_{i:02d}.wav")
        cues = []
        if index.exists():
            if not isinstance(region, dict) or region.get("file") != path.name or region.get("sha256") != digest(path):
                raise ValueError(f"Scene audio fingerprint mismatch at {i}")
            with wave.open(str(path), "rb") as src:
                if (src.getframerate(), src.getnchannels(), src.getsampwidth(), src.getnframes()) != (
                        HZ, 1, 2, region["frames"]):
                    raise ValueError(f"Audio format or length mismatch at {i}")
            last = 0
            for cue in region["cues"]:
                a, b = cue["start"], cue["end"]
                if type(a) is not int or type(b) is not int or not last <= a < b <= region["frames"]:
                    raise ValueError(f"Bad cue interval at {i}")
                cues.append((a, b, positive_text(cue["text"])))
                last = b
            spoken = "".join(t for _, _, t in cues)
            if " ".join(spoken.split()) != " ".join(row["narration"].split()) and " ".join(t for _, _, t in cues).split() != row["narration"].split():
                raise ValueError(f"Script and timed audio disagree at {i}")
        result.append((path, cues))
    return result


async def synthesize(rows, work, voice):
    import edge_tts  # Only this explicit path can send script text.
    results = []
    for i, row in enumerate(rows):
        path = work / f"take_{i:02d}.mp3"
        await edge_tts.Communicate(row["narration"], voice=voice).save(str(path))
        results.append((path, []))
    return results


def assemble(work, rows, media, takes):
    """Quantize each cut once. The padded PCM, caption offsets and video use that same cut."""
    audio, output = work / "audio", work / "output"
    audio.mkdir()
    output.mkdir()
    offset, subtitles, timeline, segments = 0, [], [], []
    with (work / "mix.pcm").open("xb") as mix:
        for i, (row, (source, duration), (path, cues)) in enumerate(zip(rows, media, takes)):
            pcm = work / f"source_{i}.pcm"
            run("-i", path, "-map", "0:a:0", "-ar", HZ, "-ac", 1, "-f", "s16le", pcm)
            count = pcm.stat().st_size // 2
            if count <= 0 or (cues and cues[-1][1] > count):
                raise ValueError(f"Empty or truncated audio at {i}")
            hold = row.get("hold")
            if hold is None:
                hold = 0 if cues else 0.4
            frames = math.ceil((count + round(hold * HZ)) / SAMPLES)
            if duration > frames / FPS + 0.0001:
                raise ValueError(f"Scene {i} would cut off the insert. Adjust its hold or source.")
            end = frames * SAMPLES
            wav = audio / f"audio_{i:02d}.wav"
            with wave.open(str(wav), "wb") as track, pcm.open("rb") as raw:
                track.setparams((1, 2, HZ, 0, "NONE", "not compressed"))
                for block in iter(lambda: raw.read(HZ * 2), b""):
                    mix.write(block)
                    track.writeframesraw(block)
                pad = (end - count) * 2
                while pad:
                    block = bytes(min(HZ * 2, pad))
                    mix.write(block)
                    track.writeframesraw(block)
                    pad -= len(block)
            pcm.unlink()
            for a, b, text in cues or [(0, count, row["narration"])]:
                text = positive_text(text).replace("\r\n", "\n")
                if "\n\n" in text or "\r" in text or stamp(offset+a) == stamp(offset+b):
                    raise ValueError(f"Invalid SRT cue at {i}")
                subtitles.append(f"{len(subtitles)+1}\n{stamp(offset+a)} --> {stamp(offset+b)}\n{text}\n")
            segment = work / f"seg_{i}.mp4"
            # Hold the last frame without stretching a demonstration or reading ahead.
            vf = f"fps={FPS},setsar=1,tpad=stop_mode=clone:stop={frames}"
            run("-noautorotate", "-i", source, "-map", "0:v:0", "-vf", vf, "-frames:v", frames,
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-video_track_timescale", 90000, segment)
            segments.append(f"file '{segment.name}'\nduration {frames / FPS:.9f}\n")
            timeline.append(dict(scene_id=row["scene_id"], start_frame=offset // SAMPLES,
                                 frames=frames, audio=wav.name, sha256=digest(wav)))
            offset += end
    listing = work / "segments.txt"
    listing.write_text("".join(segments), encoding="ascii")
    final = output / "final.mp4"
    run("-f", "concat", "-safe", 1, "-i", listing, "-f", "s16le", "-ar", HZ,
        "-ac", 1, "-i", work / "mix.pcm", "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-c:a", "aac", "-movflags", "+faststart", final)
    run("-i", final, "-map", "0:v", "-map", "0:a", "-f", "null", "-")
    (output / "final.srt").write_text("\n".join(subtitles), encoding="utf-8")
    info = dict(fps=FPS, hz=HZ, scenes=timeline, video_sha256=digest(final))
    (output / "timeline.json").write_text(json.dumps(info, indent=2), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project", required=True, type=Path)
    ap.add_argument("--out", type=Path, help="fresh build root, defaults to the project")
    modes = ap.add_mutually_exclusive_group(required=True)
    modes.add_argument("--preview", action="store_true", help="render PNGs only")
    modes.add_argument("--audio-dir", type=Path, help="approved audio_00.wav, audio_01.wav, ...")
    modes.add_argument("--allow-edge", action="store_true", help="send all spoken text to online Edge TTS")
    ap.add_argument("--voice", help="Edge voice, only with --allow-edge")
    args = ap.parse_args()
    if args.voice and not args.allow_edge:
        ap.error("--voice needs --allow-edge")
    root = args.project.resolve(strict=True)
    rows = read_scenes(root)
    target = (args.out or root).resolve()
    names = ("slides",) if args.preview else ("slides", "audio", "output")
    if any(os.path.lexists(target / name) for name in names):
        ap.error("Build exists. Preserve it and select a fresh --out directory.")
    takes = timed_inputs(args.audio_dir, rows) if args.audio_dir else None
    target.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target) as temp:
        work = Path(temp)
        media = render(root, rows, work / "slides")
        if not args.preview:
            if args.allow_edge:
                takes = asyncio.run(synthesize(rows, work, args.voice or "ja-JP-NanamiNeural"))
            assemble(work, rows, media, takes)
        # Promote the verified output directory last. No overwrite or stale segment cleanup.
        for name in names:
            if os.path.lexists(target / name):
                raise FileExistsError(f"Output appeared during build: {name}")
            (work / name).rename(target / name)
    print(f"Prepared {len(rows)} scenes in {target}. Review required.")


if __name__ == "__main__":
    main()
