"""Render a private Japanese or English narration or dialogue with sample-aligned subtitles."""
import argparse
from difflib import SequenceMatcher
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import wave

import quality
import voice
from comma_pauses import shorten
from voice import adjust_pcm as adjust
from voice import require

RATE = 24000


def split_text(text, limit=60):
    for line in text.splitlines():
        if voice.route(None, None, False, line) in voice.english_backend.MODELS:
            line = line.strip()
            while len(line) > 240:
                cuts = list(re.finditer(r"\s+", line[:241]))
                require(cuts, "Split long English words before synthesis")
                stop = cuts[-1].start()
                yield line[:stop].strip()
                line = line[stop:].strip()
            if line.strip():
                yield line.strip()
            continue
        for part in re.split(r'(?<=[。！？!?])(?![」』）！？!?])|(?<=[。！？!?][」』）])(?![、。！？!?])', line):
            part = part.strip()
            while len(part) > limit:
                cuts = [m.end() for m in re.finditer(r'[、，,\s]', part[:limit])]
                cut = cuts[-1] if cuts and cuts[-1] >= limit // 3 else limit
                yield part[:cut].rstrip()
                part = part[cut:].lstrip()
            if part:
                yield part


def inherited_voice(old, index, text, count):
    """A line number alone cannot identify the speaker after an insertion or cut."""
    voices = {item["voice"] for item in old.values()}
    if len(voices) == 1:
        return voices.pop()
    prior = old.get(index)
    if len(old) == count and prior and prior["text"] == text:
        return prior["voice"]
    matches = {item["voice"] for item in old.values() if item["text"] == text}
    require(len(matches) == 1, f"Specify voice for changed dialogue at cue {index}")
    return matches.pop()


def parse_script(path, speaker, pause, previous=None):
    require(path.is_file() and path.stat().st_size <= 1024 * 1024, "Use a UTF-8 script up to 1 MiB")
    raw = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json":
        rows = json.loads(raw)
    else:
        rows = [{"text": part} for part in split_text(raw)]
    require(isinstance(rows, list) and 1 <= len(rows) <= 2000, "Expected 1–2000 cues")
    cues = []
    for i, row in enumerate(rows, 1):
        require(isinstance(row, dict) and "text" in row
                and set(row) <= {"text", "voice", "reading", "pause_ms", "comma_pauses", "tempo"}, f"Invalid fields at cue {i}")
        text = row["text"]
        reading = row.get("reading", text)
        for value in (text, reading):
            require(isinstance(value, str) and 1 <= len(value) <= 240 and value.strip()
                    and len(value.splitlines()) == 1 and "\0" not in value and "-->" not in value,
                    f"Expected a single line of 1–240 characters at cue {i}")
        who = row.get("voice", speaker)
        if "voice" not in row and not speaker and previous:
            who = inherited_voice(previous, i, text.strip(), len(rows))
        gap = row.get("pause_ms", pause if i < len(rows) else 0)
        require(isinstance(who, str) and who, f"Specify voice at cue {i}")
        require(type(gap) is int and 0 <= gap <= 10000, f"Invalid pause at cue {i}")
        cues.append(dict(id=i, voice=who, text=text.strip(), reading=reading.strip(), pause_ms=gap))
        if "reading" not in row:
            cues[-1]["reading"] = voice.spoken_text(text.strip())
        if "tempo" in row:
            factor = row["tempo"]
            require(type(factor) in (int, float) and 0.5 <= factor <= 2, f"Invalid tempo at cue {i}")
            cues[-1]["tempo"] = factor
        if "comma_pauses" in row:
            require(row["comma_pauses"] in ("keep", "natural"), f"Invalid comma mode at cue {i}")
            cues[-1]["comma_pauses"] = row["comma_pauses"]
    return cues


def sha(data):
    return hashlib.sha256(data).hexdigest()


def resolve(cues, consent_for=(), engine=voice.DEFAULT_ENGINE):
    records, fingerprints, aliases = {}, {}, {}
    for cue in cues:
        key = cue["voice"]
        if key not in records:
            if key.startswith("profile:"):
                digest, record = voice.profile(key[8:], consent_for=consent_for)
            elif re.fullmatch(r"voicevox:[0-9]+", key):
                number = int(key[9:])
                identity = voice.speakers().get(str(number))
                require(identity, "Unknown talk style ID")
                record = dict(speaker=number, speed=1, identity=identity)
                digest = sha(json.dumps(record).encode())
            else:
                if not aliases:
                    for n, (label, _, data) in voice.bundled().items():
                        aliases[label] = aliases[str(n)] = data
                alias = str(int(key)) if re.fullmatch("[0-9]{1,3}", key) else key.lower()
                require(alias in aliases, "Unknown voice. Check presets or use profile:NAME.")
                record = aliases[alias]
                digest = sha(record["reference"] + record["transcript"].encode())
            records[key], fingerprints[key] = record, digest
        cue["source_sha256"] = fingerprints[key]
        require(engine not in voice.english_backend.MODELS or "reference" in records[key],
                "VOICEVOX requires Japanese")
        cue["engine"] = engine if "reference" in records[key] else "voicevox"
        if cue["engine"] != "voicevox":
            cue["revision"] = voice.revision(engine)
        if cue["engine"] == "voicevox" and key.startswith("profile:"):
            cue["preset_paced"] = records[key]["speed"] is not None
    for record in records.values():
        if "speed" in record and record["speed"] is None:
            record["speed"] = 1
    return records


def renderer(records, device, batch_size):
    model = None

    def render(cues, folder):
        nonlocal model
        clones = []
        for cue in cues:
            record = records[cue["voice"]]
            if "reference" in record:
                clones.append(cue)
            else:
                clip(folder, cue).write_bytes(voice.voicevox(cue["reading"], **record))
        if not clones:
            return
        if model is None:
            model = voice.Cloner(clones[0]["engine"], device)
        for start in range(0, len(clones), batch_size):
            batch = clones[start:start + batch_size]
            waves = model.batch([c["reading"] for c in batch], [records[c["voice"]] for c in batch])
            for cue, wav in zip(batch, waves, strict=True):
                clip(folder, cue).write_bytes(wav)
    return render


def clip(folder, cue):
    return folder / f'{cue["id"]:04}.wav'


def read_file(path, limit):
    require(path.resolve() == path.absolute() and path.is_file()
            and path.stat().st_size <= limit, "Invalid job file")
    return path.read_bytes()


def previous_job(source):
    if not source:
        return {}
    data = json.loads(read_file(source / "manifest.json", voice.LIMIT))
    require(data["version"] == 1, "Unsupported job version")
    old = {c["id"]: c for c in data["cues"]}
    require(old and len(old) == len(data["cues"]), "Invalid cue IDs in source")
    for prior in old.values():
        # Before Irodori, qwen was always the 0.6B Base checkpoint.
        if prior.get("engine") == "qwen":
            prior.setdefault("revision", "0.6B-Base")
    return old


def select_engine(old, requested):
    if requested:
        return requested
    engines = {c.get("engine") for c in old.values()} - {"voicevox"}
    if not engines:
        return voice.DEFAULT_ENGINE
    require(len(engines) == 1 and engines <= set(voice.ENGINES),
            "Confirm the source model and specify --engine")
    engine = engines.pop()
    require(all(c.get("revision") == voice.revision(engine)
                for c in old.values() if c["engine"] == engine),
            "Source revision differs. Confirm --engine for regeneration")
    return engine


def reuse(old, source, folder, cues, redo):
    pending = []
    for cue in cues:
        prior = old.get(cue["id"])
        same = (prior and prior.get("revision") == cue.get("revision")
                and all(prior.get(k) == cue[k] for k in ("voice", "reading", "source_sha256", "engine")))
        if same and cue["id"] not in redo:
            raw = read_file(clip(source, cue), voice.LIMIT)
            require(sha(raw) == prior["sha256"], f'Damaged clip. Use --redo {cue["id"]}')
            clip(folder, cue).write_bytes(raw)
            cue["action"] = "reused"
        else:
            cue["action"] = "generated"
            pending.append(cue)
    return pending


def inspect_clip(path):
    data = read_file(path, voice.LIMIT)
    info = voice.inspect(data)
    require(info["hz"] == RATE, "Expected 24 kHz audio")
    return dict(sha256=sha(data), peak_warning=info["check_peak"])


def transcribe(folder, cues, model):
    language = "en" if cues and cues[0]["engine"] in voice.english_backend.MODELS else "ja"
    return quality.transcribe({c["id"]: clip(folder, c) for c in cues}, model, language)


def normalize(value):
    value = unicodedata.normalize("NFKC", value).casefold()
    # Accept 一つ / 1つ without collapsing arbitrary kanji or multi-digit numbers.
    digits = "一二三四五六七八九"
    value = re.sub(r"(?<![〇零一二三四五六七八九十百千万億兆0-9])([一二三四五六七八九])(?=つ)",
                   lambda m: str(digits.index(m[1]) + 1), value)
    return "".join(ch for ch in value
                   if not ch.isspace() and ch not in "。、，,!?！？「」『』（）()…・\'\"")


def score(cue, heard):
    def comparable(value):
        if cue.get("engine") not in voice.english_backend.MODELS:
            return normalize(value)
        # Keep multi-digit numbers and identifiers intact. Never rewrite script or captions.
        names = "zero one two three four five six seven eight nine".split()
        value = re.sub(r"\b[0-9]\b", lambda m: names[int(m[0])], value)
        return normalize(value).rstrip(".")
    actual = comparable(heard)
    targets = {comparable(cue[k]) for k in ("text", "reading")} - {""}
    ratio = max((SequenceMatcher(None, t, actual, autojunk=False).ratio() for t in targets), default=0)
    return dict(heard=heard, similarity=round(ratio, 5), status="match" if actual in targets else "review")


def japanese_checks(folder, cues, records, inspector):
    paths = {c["id"]: clip(folder, c) for c in cues}
    texts = {c["id"]: c["reading"] for c in cues}
    references = {c["id"]: records[c["voice"]].get("reference") for c in cues}
    checks = inspector.check(paths, texts, references)
    for c in cues:
        q = checks[c["id"]]
        c.update(quality=q, status=q["status"])
        if q["primary"]:
            c.update(heard=q["primary"]["heard"], similarity=q["primary"]["similarity"])


def review_japanese(folder, cues, records, inspector, retry, render):
    for c in cues:
        c.update(inspect_clip(clip(folder, c)))
    japanese_checks(folder, cues, records, inspector)
    pending = [c for c in cues if retry and c["action"] == "generated"
               and c["engine"] in voice.ENGINES and quality.retry_needed(c["quality"])]
    if not pending:
        return
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        trial = Path(tmp)
        candidates = [c.copy() for c in pending]
        render(candidates, trial)
        for c in candidates:
            c.update(inspect_clip(clip(trial, c)))
        japanese_checks(trial, candidates, records, inspector)
        for old, new in zip(pending, candidates, strict=True):
            # Never promote a candidate with an unresolved reading or waveform warning.
            # Speaker warnings are deliberately independent of both decisions.
            take = (new["status"] == "match" and not new["peak_warning"]
                    and new["similarity"] > old["similarity"])
            audit = dict(initial=old["similarity"], candidate=new["similarity"], selected=take,
                         initial_quality=old["quality"] if take else None)
            if take:
                clip(trial, new).replace(clip(folder, old))
                old.update(new, action="retried")
            old["retry"] = audit


def quality_summary(cues):
    def ids(test):
        return [c["id"] for c in cues if c.get("quality") and test(c["quality"])]
    return dict(primary="chibi-asr-v2", beam=1,
                checked=ids(lambda q: q["primary"] is not None),
                secondary=ids(lambda q: q["secondary"] is not None),
                waveform=ids(lambda q: q["wave"]["flags"]),
                speaker_warnings=ids(lambda q: q["speaker"]["status"] == "warning"),
                speaker_unavailable=ids(lambda q: q["speaker"]["status"] == "unavailable"),
                incomplete=ids(lambda q: q.get("error")))


def review(folder, cues, model, retry, render):
    for c in cues:
        c.update(inspect_clip(clip(folder, c)), status="unchecked")
    if not model:
        return
    heard = transcribe(folder, cues, model)
    for c in cues:
        c.update(score(c, heard[c["id"]]))
    pending = [c for c in cues if c["status"] == "review" and c["action"] != "reused"
               and c["engine"] in voice.ENGINES]
    if not retry or not pending:
        return
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        trial = Path(tmp)
        render(pending, trial)
        checks = [inspect_clip(clip(trial, c)) for c in pending]
        heard = transcribe(trial, pending, model)
        for c, check in zip(pending, checks):
            result = score(c, heard[c["id"]])
            c["retry"] = {"initial": c["similarity"], "candidate": result["similarity"]}
            if result["similarity"] > c["similarity"]:
                clip(trial, c).replace(clip(folder, c))
                c.update(check, **result, action="retried")


def timestamp(frames):
    seconds, ms = divmod((frames * 1000 + RATE // 2) // RATE, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"


def cue_tempo(cue, default):
    # An explicit cue rate replaces the job rate, never multiply the two.
    if "tempo" in cue:
        return cue["tempo"]
    if default is not None:
        return default
    return 1 if cue.get("preset_paced") else voice.STANDARD_TEMPO


def assemble(folder, cues, tempo, comma_pauses="natural", lead_in_ms=voice.LEAD_IN_MS):
    frames = 0
    subtitles = []
    audio = folder / "audio.wav"
    with wave.open(str(audio), "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        for c in cues:
            with wave.open(str(clip(folder, c)), "rb") as src:
                factor = cue_tempo(c, tempo)
                c["tempo"] = factor
                raw = adjust(src.readframes(src.getnframes()), factor)
                mode = c.get("comma_pauses", comma_pauses)
                if comma_pauses == "keep":
                    mode = "keep"
                c["comma_pauses"] = mode
                c["paced_frames"] = len(raw) // 2
                c["comma_cuts"] = []
                if mode == "natural" and c["engine"] in voice.ENGINES:
                    raw, c["comma_cuts"] = shorten(raw, c["reading"])
                # Only the final mix gets a lead-in. Raw cues remain reusable.
                if c is cues[0]:
                    frames = voice.lead_frames(raw, RATE, lead_in_ms)
                    out.writeframesraw(bytes(2 * frames))
                start = frames
                frames += len(raw) // 2
                c.update(start_frame=start, end_frame=frames)
                gap = c["pause_ms"] * RATE // 1000
                require(frames + gap <= (2**32 - 45) // 2, "Split the script into smaller jobs")
                out.writeframesraw(raw)
                out.writeframesraw(bytes(2 * gap))
                subtitles.append(f'{c["id"]}\n{timestamp(start)} --> {timestamp(frames)}\n{c["text"]}\n\n')
                frames += gap
    with wave.open(str(audio), "rb") as src:
        require(src.getnframes() == frames and audio.stat().st_size == frames * 2 + 44,
                "Final WAV length mismatch")
    (folder / "captions.srt").write_text("".join(subtitles), encoding="utf-8", newline="\n")
    return frames


def export_scenes(folder, cues, ends):
    """Split the finished PCM, including each trailing pause, without another tempo pass."""
    target = folder / "scenes"
    target.mkdir()
    regions = []
    first = 0
    with wave.open(str(folder / "audio.wav"), "rb") as source:
        for index, end in enumerate(ends):
            offset = cues[first]["start_frame"] if first else 0
            stop = cues[end]["start_frame"] if end < len(cues) else source.getnframes()
            path = target / f"audio_{index:02d}.wav"
            require(source.tell() == offset, "Scene boundary mismatch")
            with wave.open(str(path), "wb") as dst:
                dst.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                while source.tell() < stop:
                    block = source.readframes(min(RATE, stop - source.tell()))
                    require(block, "Incomplete scene audio")
                    dst.writeframesraw(block)
            with path.open("rb") as saved:
                checksum = hashlib.sha256()
                for chunk in iter(lambda: saved.read(1024 * 1024), b""):
                    checksum.update(chunk)
                digest = checksum.hexdigest()
            regions.append(dict(file=path.name, frames=stop - offset, sha256=digest,
                                cues=[dict(text=c["text"], start=c["start_frame"] - offset,
                                           end=c["end_frame"] - offset) for c in cues[first:end]]))
            first = end
    # Strip cast, readings, model and account data. The text and audio are still private.
    timing = dict(version=1, hz=RATE, scenes=regions)
    (target / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=2),
                                        encoding="utf-8", newline="\n")


def run():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("name", type=voice.name)
    p.add_argument("--script", required=True, type=Path)
    p.add_argument("--voice")
    voice.add_engine(p)
    voice.add_consent_option(p)
    voice.add_lead_option(p)
    p.add_argument("--tempo", type=float, help="Absolute tempo for cues without tempo, 0.5–2.0 (standard 1.1; 1 = unscaled)")
    p.add_argument("--comma-pauses", choices=("natural", "keep"), default="natural",
                   help="Shorten matched Japanese comma gaps after pacing, or keep the take")
    p.add_argument("--pause-ms", type=int, default=200)
    p.add_argument("--device", choices=["cpu", "cuda:0"], default="cpu")
    p.add_argument("--batch-size", type=int, choices=range(1, 7), default=1)
    p.add_argument("--from", dest="source", type=voice.name)
    p.add_argument("--redo", type=int, nargs="+", default=[])
    p.add_argument("--scene-ends", nargs="+", type=int, metavar="CUE",
                   help="Also export timed scene WAVs ending at these 1-based cue numbers, including the last")
    p.add_argument("--asr", type=Path, help="Trusted local Whisper .pt weights for secondary JA or primary EN")
    p.add_argument("--auto-retry", action="store_true")
    args = p.parse_args()
    require(0 <= args.lead_in_ms <= 10000, "Lead-in must be 0–10000 ms")
    dest = voice.local("jobs", args.name, "")
    require(not dest.exists(), "Choose an unused job name")
    require(0 <= args.pause_ms <= 10000, "Pause must be 0–10000 ms")
    require(not args.no_asr or not (args.auto_retry or args.asr), "--no-asr conflicts with --asr/--auto-retry")
    require(args.tempo is None or 0.5 <= args.tempo <= 2, "Use tempo 0.5–2.0")
    if args.asr:
        require(args.asr.suffix == ".pt" and args.asr.is_file(), "Check local Whisper .pt weights")
    source = voice.local("jobs", args.source, "") if args.source else None
    old = previous_job(source)
    cues = parse_script(args.script, args.voice, args.pause_ms, old)
    text = " ".join(c["reading"] for c in cues)
    if old and not args.engine:
        prior_engine = select_engine(old, None)
        was_english = prior_engine in voice.english_backend.MODELS
        language = args.language or ("en" if was_english else "ja")
        if (language == "en") != was_english or (language == "en" and args.commercial):
            engine = voice.route(None, language, args.commercial)
        else:
            engine = prior_engine
    else:
        engine = voice.route(args.engine, args.language, args.commercial, text)
    japanese = engine not in voice.english_backend.MODELS
    if args.auto_retry:
        require(args.asr or (japanese and not quality.readiness(voice.ROOT)["missing"]),
                "Install local Japanese checks or supply --asr for English")
    if args.redo:
        require(all(c.get("engine") in ("voicevox", engine) and
                    (c["engine"] == "voicevox" or c.get("revision") == voice.revision(engine))
                    for c in old.values()), "A partial redo must keep the source engine and revision")
    require(not args.redo or (args.source and all(1 <= i <= len(cues) for i in args.redo)),
            "Use --redo with --from and valid cue numbers")
    for cue in cues:
        prior = old.get(cue["id"])
        if old and args.tempo is None and "tempo" not in cue:
            options = [c for c in old.values() if c["voice"] == cue["voice"]]
            matching = [c for c in options if c["text"] == cue["text"]]
            factors = {c.get("tempo") for c in (matching or options)}
            if prior in options and len(old) == len(cues) and prior["text"] == cue["text"]:
                factor = prior.get("tempo")
            else:
                require(len(factors) <= 1, f"Specify tempo at cue {cue['id']}")
                factor = next(iter(factors), None)
            if factor is not None:
                require(type(factor) in (float, int) and 0.5 <= factor <= 2, "Invalid source tempo")
                cue["tempo"] = factor
    if args.scene_ends:
        require(0 < args.scene_ends[0] and args.scene_ends == sorted(set(args.scene_ends))
                and args.scene_ends[-1] == len(cues), "Use increasing scene ends through the final cue")
    # キャッシュ再利用や一部再生成でも、台本中の指定を許諾の代わりにしない。
    records = resolve(cues, args.consent_for, engine)
    needs_adjust = any(cue_tempo(c, args.tempo) != 1 for c in cues)
    require(not needs_adjust or shutil.which("ffmpeg"), "Install local FFmpeg for tempo adjustment")
    render = renderer(records, args.device, args.batch_size)
    voice.ROOT.mkdir(mode=0o700, exist_ok=True)
    dest.parent.mkdir(mode=0o700, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp)
        pending = reuse(old, source, folder, cues, args.redo)
        render(pending, folder)
        summary = {}
        if japanese:
            inspector = quality.Inspector(voice.ROOT, args.asr, args.no_asr)
            review_japanese(folder, cues, records, inspector, args.auto_retry, render)
            summary = {"quality": quality_summary(cues)}
        else:
            review(folder, cues, args.asr, args.auto_retry, render)
        frames = assemble(folder, cues, args.tempo, args.comma_pauses, args.lead_in_ms)
        if args.scene_ends:
            export_scenes(folder, cues, args.scene_ends)
        inherited = {c["tempo"] for c in cues} if source else set()
        tempo = args.tempo or (inherited.pop() if len(inherited) == 1 else voice.STANDARD_TEMPO)
        job = dict(version=1, source=args.source, tempo=tempo, **summary,
                   hz=RATE, frames=frames, lead_in_ms=args.lead_in_ms, lead_added_frames=cues[0]["start_frame"],
                   comma_pauses=args.comma_pauses, cues=cues)
        data = json.dumps(job, ensure_ascii=False, indent=2).encode()
        require(len(data) <= voice.LIMIT, "Split the job into smaller scripts")
        (folder / "manifest.json").write_bytes(data)
        require(not dest.exists(), "Choose an unused job name")
        folder.rename(dest)
    wav = dest / "audio.wav"
    return dict(folder=str(dest), wav=str(wav), **voice.listening_copy(wav, args.wav_only),
                seconds=round(frames / RATE, 3), cues=len(cues),
                engines=sorted({c["engine"] for c in cues}),
                comma_cuts=sum(len(c["comma_cuts"]) for c in cues),
                reused=len(cues) - len(pending), **summary,
                asr=bool(summary["quality"]["checked"]) if japanese else bool(args.asr),
                review=[c["id"] for c in cues if c["status"] == "review"],
                retries=[c["id"] for c in cues if "retry" in c],
                peaks=[c["id"] for c in cues if c["peak_warning"]])


if __name__ == "__main__":
    try:
        print(json.dumps(run(), ensure_ascii=False))
    except voice.InputError as exc:
        sys.exit(str(exc))
    except Exception as exc:
        sys.exit(f"Job failed ({type(exc).__name__}). Check script, files, engines and local dependencies.")
