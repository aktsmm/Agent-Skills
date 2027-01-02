"""Local Japanese and English narration with private WAV and MP3 output."""
import argparse
import array
import base64
import hashlib
import html
import importlib.util
import io
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlencode
import urllib.request as http
import wave

import english_backend
import quality
from comma_pauses import shorten
from prepare_irodori import MODELS as IRODORI_MODELS, RUNTIME

ASSETS = Path(__file__).resolve().parents[1] / "assets"
ROOT = Path.home() / ".voice-generator"
MODELS = {"design": "1.7B-VoiceDesign", "base": "0.6B-Base"}
LIMIT = 16 * 1024 * 1024
STANDARD_TEMPO = 1.1  # Raw speech multiplier heard at normal playback.


class InputError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise InputError(message)


def name(value):
    if not re.fullmatch("[a-z][a-z0-9_-]{0,47}", value) or re.fullmatch(
            "con|prn|aux|nul|com[0-9]|lpt[0-9]", value):
        raise argparse.ArgumentTypeError("Use a short lowercase label starting with a letter")
    return value


def local(kind, label, suffix):
    folder = ROOT / kind
    target = folder / (name(label) + suffix)
    for p in (ROOT, folder, target):
        require(p.resolve() == p.absolute() and not p.is_symlink(), "Linked storage refused")
    require(not any((p / ".git").exists() for p in folder.parents)
            and not (folder / ".git").exists(), "Keep private files outside Git")
    return target


def save(path, data):
    ROOT.mkdir(mode=0o700, exist_ok=True)
    path.parent.mkdir(mode=0o700, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp = Path(tmp.name)
        try:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
            tmp.close()
            os.link(temp, path)  # Atomic and no overwrite, including concurrent runs.
        finally:
            tmp.close()
            temp.unlink(missing_ok=True)


def listening_copy(wav, wav_only=False):
    """Publish only a decodable MP3, without changing the WAV or overwriting a prior export."""
    if wav_only:
        return {}
    dest = wav.with_suffix(".mp3")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {"mp3_warning": "FFmpeg unavailable. Use the WAV."}
    if os.path.lexists(dest):
        return {"mp3_warning": "MP3 already exists. Use the new WAV."}
    try:
        with tempfile.TemporaryDirectory(dir=wav.parent) as tmp:
            encoded = Path(tmp) / "listen.mp3"
            cmd = [ffmpeg, "-nostdin", "-v", "error", "-xerror"]
            subprocess.run([*cmd, "-i", str(wav), "-map_metadata", "-1", "-c:a", "libmp3lame",
                            "-b:a", "160k", str(encoded)], check=True, stderr=subprocess.DEVNULL)
            subprocess.run([*cmd, "-i", str(encoded), "-f", "null", "-"],
                           check=True, stderr=subprocess.DEVNULL)
            os.link(encoded, dest)
        return {"mp3": str(dest)}
    except (OSError, subprocess.CalledProcessError) as exc:
        return {"mp3_warning": f"MP3 export or validation failed ({type(exc).__name__}). Use the WAV."}


def spoken_text(text):
    # Only an unambiguous standalone reading. Never rewrite captions or references.
    return re.sub(r"(?<![一-龯々])今朝(?=$|[\s、。！？!?」』,.]|は|の|から|まで|も|に|さ[、。])", "けさ", text)


def read_text(path, limit=240):
    require(path.is_file() and path.stat().st_size <= 8192, "Expected a short UTF-8 file")
    value = path.read_text(encoding="utf-8-sig").strip()
    require(0 < len(value) <= limit and "\0" not in value, f"Use 1–{limit} characters per cue")
    return value


def inspect(data, reference=False):
    require(0 < len(data) <= LIMIT, "Invalid WAV size")
    with wave.open(io.BytesIO(data)) as w:
        rate, count = w.getframerate(), w.getnframes()
        require(w.getsampwidth() == 2 and w.getnchannels() == 1 and 16000 <= rate <= 48000,
                "Expected 16–48 kHz mono PCM16 WAV")
        raw = w.readframes(count)
        require(count and len(raw) == count * 2, "Empty or truncated WAV")
    seconds = count / rate
    if reference:
        require(3 <= seconds <= 30, "Use 3–30 seconds for a reference")
    samples = array.array("h", raw)
    if sys.byteorder != "little":
        samples.byteswap()
    peak = max(map(abs, samples))
    rms = math.sqrt(sum(x*x for x in samples) / count)
    require(rms >= 32 and max(samples) > min(samples), "Silent or near-silent WAV")
    return dict(seconds=round(seconds, 3), hz=rate, peak=peak,
                rms_dbfs=round(20 * math.log10(rms / 32768), 1), check_peak=peak >= 32767)


class NoRedirect(http.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def api(route, params=None, body=None):
    url = "http://127.0.0.1:50021/" + route
    if params is not None:
        url += "?" + urlencode(params)
    client = http.build_opener(http.ProxyHandler({}), NoRedirect())
    req = http.Request(url, body, {"Content-Type": "application/json"})
    with client.open(req, timeout=60 if body is not None else 4) as response:
        result = response.read(LIMIT + 1)
    require(len(result) <= LIMIT, "Oversized response")
    return result


def speakers():
    return {str(s["id"]): [person["name"], s["name"]]
            for person in json.loads(api("speakers")) for s in person["styles"]
            if s.get("type", "talk") in ("talk", "streaming_talk")}


def voicevox(text, speaker, speed, pitch=0, intonation=1, identity=None):
    require(0.5 <= speed <= 2 and -0.15 <= pitch <= 0.15 and 0 <= intonation <= 2,
            "Invalid voice settings")
    if identity is not None:
        require(speakers().get(str(speaker)) == identity, "Voice changed, review preset")
    else:
        require(str(speaker) in speakers(), "Unknown talk style ID")
    query = json.loads(api("audio_query", dict(speaker=speaker, text=text), b""))
    query.update(speedScale=speed, pitchScale=pitch, intonationScale=intonation, outputSamplingRate=24000, outputStereo=False)
    return api("synthesis", dict(speaker=speaker), json.dumps(query).encode())


def load_model(device, design):
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
    path = ROOT / "models" / MODELS["design" if design else "base"]
    require((path / "config.json").is_file(), "Install local model first")
    import torch
    from qwen_tts import Qwen3TTSModel

    require(device == "cpu" or torch.cuda.is_available(), "CUDA unavailable, select CPU explicitly")
    dtype = torch.float32 if device == "cpu" else (
        torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16)
    model = Qwen3TTSModel.from_pretrained(str(path), device_map=device, dtype=dtype,
                                         attn_implementation="eager")
    return model


def qwen(text, device, *, instruction=None, reference=None, transcript=None):
    model = load_model(device, bool(instruction))
    import soundfile as sf
    if instruction:
        waves, rate = model.generate_voice_design(text=text, language="Japanese", instruct=instruction)
    else:
        audio, sr = sf.read(io.BytesIO(reference), dtype="float32")
        waves, rate = model.generate_voice_clone(text=text, language="Japanese",
                                                ref_audio=(audio, sr), ref_text=transcript)
    return encode_wave(waves[0], rate)


DEFAULT_ENGINE = "irodori"
ENGINES = (*IRODORI_MODELS, *english_backend.MODELS, "qwen")


def add_engine(parser):
    parser.add_argument("--engine", choices=ENGINES, help="Override the language default")
    parser.add_argument("--language", choices=("ja", "en"), help="Language of the script")
    parser.add_argument("--commercial", action="store_true", help="Use VoxCPM2 for commercial English")
    parser.add_argument("--no-asr", action="store_true", help="Skip recognition, retain waveform and speaker warnings")
    parser.add_argument("--wav-only", action="store_true", help="Skip the MP3 listening copy")


def route(engine, language, commercial, text=""):
    if language is None:
        if engine:
            language = "en" if engine in english_backend.MODELS else "ja"
        else:
            language = "en" if re.search("[a-zA-Z]", text) and not re.search(
                r"[ぁ-ヿ一-鿿々ｦ-ﾟ]", text) else "ja"
    if language == "en":
        require(engine is None or engine in english_backend.MODELS, "Choose an English model")
        require(not commercial or engine != "omnivoice", "Commercial English requires VoxCPM2")
        return engine or ("voxcpm2" if commercial else "omnivoice")
    require(engine not in english_backend.MODELS, "Choose a Japanese model")
    return engine or DEFAULT_ENGINE


def revision(engine):
    if engine in english_backend.MODELS:
        return english_backend.MODELS[engine][2]
    return MODELS["base"] if engine == "qwen" else IRODORI_MODELS[engine][1]


def missing(engine):
    root = ROOT / "models"
    if engine in english_backend.MODELS:
        paths = [root / p for p in english_backend.required(engine)]
        packages = ["scipy", "torchaudio", "safetensors", "tokenizers"]
    elif engine == "qwen":
        paths = [root / MODELS["base"] / p for p in
                 ("config.json", "model.safetensors", "speech_tokenizer/model.safetensors")]
        packages = ["qwen_tts"]
    else:
        folder = root / RUNTIME
        paths = [folder / p for p in ("weights.pth", "irodori_tts/inference_runtime.py",
                                      "dacvae/model/dacvae.py")]
        paths += [folder / IRODORI_MODELS[engine][0] / p for p in
                  ("model.safetensors", "tokenizer/tokenizer.json", "tokenizer/tokenizer_config.json")]
        packages = ["transformers", "torchaudio", "einops", "safetensors", "tokenizers", "huggingface_hub"]
    return ([str(p.relative_to(root)) for p in paths if not p.is_file() or not p.stat().st_size]
            + [p for p in packages + ["torch", "soundfile", "numpy"] if not importlib.util.find_spec(p)])


class Cloner:
    """One runtime per job, reused for all speakers and ASR retries."""
    def __init__(self, engine, device):
        self.engine = engine
        if engine == "qwen":
            self.model = load_model(device, False)
        else:
            absent = missing(engine)
            require(not absent, f"{engine} missing: {', '.join(absent)}")
            if engine in english_backend.MODELS:
                from english_backend import Synth
            else:
                from irodori_backend import Synth
            try:
                self.model = Synth(ROOT, engine, device)
            except RuntimeError as exc:
                raise engine_error(engine, exc) from exc

    def batch(self, texts, records):
        if self.engine != "qwen":
            for text, r in zip(texts, records, strict=True):
                try:
                    ref = r if self.engine in english_backend.MODELS else r["reference"]
                    yield encode_wave(self.model.render(text, ref), 24000)
                except RuntimeError as exc:
                    raise engine_error(self.engine, exc) from exc
            return
        import soundfile as sf
        waves, rate = self.model.generate_voice_clone(
            text=texts, language="Japanese",
            ref_audio=[sf.read(io.BytesIO(r["reference"]), dtype="float32") for r in records],
            ref_text=[r["transcript"] for r in records])
        for samples in waves:
            yield encode_wave(samples, rate)


def engine_error(engine, exc):
    if "out of memory" in str(exc).lower():
        return InputError(f"{engine}: insufficient memory. Check GPU usage or request CPU.")
    if engine in english_backend.MODELS:
        return InputError(f"{engine}: check local English runtime and device (references/run.md)")
    return InputError(f"{engine}: check runtime versions and verify weights with prepare_irodori.py")


def clone(engine, text, device, **record):
    if engine == "qwen":
        return qwen(text, device, **record)
    return next(Cloner(engine, device).batch([text], [record]))


def encode_wave(samples, rate):
    import soundfile as sf
    buf = io.BytesIO()
    sf.write(buf, samples, rate, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def adjust_pcm(raw, tempo, rate=24000):
    if tempo == 1:
        return raw
    require(0.5 <= tempo <= 2 and shutil.which("ffmpeg"), "Use tempo 0.5–2.0 with local FFmpeg")
    result = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-f", "s16le", "-ar", str(rate), "-ac", "1",
         "-i", "pipe:0", "-af", f"atempo={tempo}", "-f", "s16le", "pipe:1"],
        input=raw, capture_output=True, timeout=120, check=True)
    require(result.stdout and len(result.stdout) % 2 == 0, "Invalid tempo output")
    return result.stdout


LEAD_IN_MS = 420


def add_lead_option(parser):
    parser.add_argument("--lead-in-ms", type=int, default=LEAD_IN_MS,
                        help="Minimum opening quiet in ms (420, 0 preserves source timing)")


def lead_frames(raw, rate, ms):
    """Count existing quiet at delivery speed. Keep even very soft onsets intact."""
    target = round(rate * ms / 1000)
    samples = array.array("h", raw[:2 * target])
    if sys.byteorder != "little":
        samples.byteswap()
    # Peak below about -50 dBFS counts as quiet. Never trim or mute samples.
    return next((target - i for i, x in enumerate(samples) if abs(x) >= 104), 0)


def with_lead(data, ms):
    if not ms:
        return data
    with wave.open(io.BytesIO(data), "rb") as src:
        require(src.getparams()[:2] == (1, 2), "Expected mono PCM16 WAV")
        rate, count = src.getframerate(), src.getnframes()
        require(16000 <= rate <= 48000, "Expected 16–48 kHz WAV")
        pcm = src.readframes(count)
        require(len(pcm) == count * 2, "Truncated WAV")
    extra = lead_frames(pcm, rate, ms)
    return pcm_wave(bytes(2 * extra) + pcm, rate) if extra else data


def pcm_wave(pcm, rate):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        out.writeframes(pcm)
    return buf.getvalue()


def pace_wave(data, tempo):
    if tempo is None:
        tempo = STANDARD_TEMPO
    if tempo == 1:
        return data
    with wave.open(io.BytesIO(data), "rb") as src:
        require(src.getnchannels() == 1 and src.getsampwidth() == 2, "Expected mono PCM16 WAV")
        rate = src.getframerate()
        pcm = adjust_pcm(src.readframes(src.getnframes()), tempo, rate)
    return pcm_wave(pcm, rate)


def profile(label, expected=None, *, consent_for=()):
    path = local("profiles", label, ".json")
    require(path.stat().st_size < 2 * LIMIT, "Oversized profile")
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    require(expected is None or digest == expected, "Profile changed. Review and create a new cast.")
    record = json.loads(raw)
    source = record.pop("source")
    if source == "voicevox":
        require(set(record) == {"speaker", "speed", "pitch", "intonation", "identity"},
                "Invalid preset")
    else:
        require(source in ("design", "own", "authorized"), "Unknown profile type")
        # 登録時の保存許可と今回の台本への利用許可は別。許可を次回へ持ち越さない。
        if source == "authorized":
            require(label in consent_for, "Check speaker consent for this use and pass --consent-for NAME")
        data = base64.b64decode(record["wav"], validate=True)
        inspect(data, True)
        require(isinstance(record["transcript"], str) and 0 < len(record["transcript"]) <= 240,
                "Invalid transcript")
        record = dict(reference=data, transcript=record["transcript"])
    return digest, record


def cast(label, members=None, *, consent_for=()):
    path = local("casts", label, ".json")
    if members:
        entries = []
        for item in members:
            number, sep, key = item.partition("=")
            require(sep and re.fullmatch(r"[0-9]{1,3}", number) and int(number) > 0,
                    "Use number=profile, for example 2=guide")
            entries.append([int(number), name(key), profile(key, consent_for=consent_for)[0]])
    else:
        require(path.stat().st_size <= 16000, "Oversized cast")
        entries = json.loads(path.read_bytes())
    require(1 <= len(entries) <= 99, "Use 1–99 profiles")
    result = {}
    for n, key, digest in entries:
        require(type(n) is int and 1 <= n <= 999 and n not in result
                and isinstance(digest, str) and re.fullmatch("[a-f0-9]{64}", digest),
                "Invalid or duplicate number")
        result[n] = (name(key), digest)
    require(len({x[0] for x in result.values()}) == len(result), "Duplicate profile")
    if members:
        save(path, json.dumps(entries).encode())
    return result


def bundled(selectors=()):
    """Read only packaged recordings. Never consult the user's profiles."""
    directory = ASSETS / "voices"
    manifest = directory / "catalog.json"
    require(manifest.resolve() == manifest.absolute(), "Linked catalog refused")
    catalog = json.loads(manifest.read_bytes())
    text = catalog["transcript"]
    require(isinstance(text, str) and 0 < len(text.strip()) <= 240, "Invalid sample transcript")
    voices = {}
    aliases = {}
    for item in catalog["voices"]:
        n, key = item["number"], name(item["key"])
        require(type(n) is int and 1 <= n <= 999 and n not in voices and key not in aliases,
                "Invalid or duplicate bundled voice")
        path = directory / (key + ".wav")
        require(path.resolve() == path.absolute(), "Linked audio refused")
        data = load_audio(path)
        require(hashlib.sha256(data).hexdigest() == item["sha256"], "Bundled audio mismatch")
        inspect(data, True)
        voices[n] = (key, item["style"], dict(reference=data, transcript=text))
        aliases[key] = aliases[str(n)] = n
    require(voices, "No bundled voices")
    if not selectors:
        return voices
    selected = {}
    for value in selectors:
        alias = str(int(value)) if re.fullmatch("[0-9]{1,3}", value) else value.lower()
        require(alias in aliases, "Unknown bundled voice. Run presets for the list.")
        number = aliases[alias]
        require(number not in selected, "Duplicate voice")
        selected[number] = voices[number]
    return selected


def comma_wave(data, text, mode):
    if mode == "keep":
        return data, []
    with wave.open(io.BytesIO(data), "rb") as src:
        if src.getparams()[:3] != (1, 2, 24000):
            return data, []
        pcm, cuts = shorten(src.readframes(src.getnframes()), text)
    if not cuts:
        return data, []
    return pcm_wave(pcm, 24000), cuts


def compare(label, group, text, device, selectors=None, batch_size=6, tempo=None, *,
            engine=DEFAULT_ENGINE, wav_only=False, no_asr=False, consent_for=(), comma_pauses="natural", lead_in_ms=LEAD_IN_MS):
    dest = local("output", label, ".html")
    require(not dest.exists(), "Choose an unused comparison name")
    if selectors is not None:
        entries = bundled(selectors)
    else:
        members = cast(group)
        require(len(members) <= 12, "Compare up to 12 voices at a time")
        entries = {n: (pair[0], "", profile(*pair, consent_for=consent_for)[1]) for n, pair in members.items()}
    records = {n: item[2] for n, item in entries.items()}
    if text is None:
        require(selectors is not None, "Preview only supports bundled voices")
        return save_player(dest, entries, {n: r["reference"] for n, r in records.items()}, True)
    text = spoken_text(text)
    clips = {}
    keys = [n for n, record in records.items() if "reference" in record]
    require(engine not in english_backend.MODELS or len(keys) == len(records), "VOICEVOX requires Japanese")
    if keys:
        model = Cloner(engine, device)
        for i in range(0, len(keys), batch_size):
            batch = keys[i:i+batch_size]
            clips_raw = model.batch([text] * len(batch), [records[n] for n in batch])
            for n, raw in zip(batch, clips_raw, strict=True):
                paced = pace_wave(raw, tempo)
                clips[n], _ = comma_wave(paced, text, comma_pauses)
    for n in entries:
        if n not in clips:
            clips[n] = speak_preset(text, records[n], tempo)
        clips[n] = with_lead(clips[n], lead_in_ms)
    checks = {}
    if engine not in english_backend.MODELS:
        # Check the new clips only. Never analyze a bundled preview or a stored recording as output.
        ROOT.mkdir(mode=0o700, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            paths = {}
            for n, data in clips.items():
                paths[n] = Path(tmp) / f"{n:02}.wav"
                paths[n].write_bytes(data)
            checks = quality.Inspector(ROOT, no_asr=no_asr).check(
                paths, dict.fromkeys(paths, text), {n: r.get("reference") for n, r in records.items()})
    result = save_player(dest, entries, clips, False)
    if checks:
        result["quality"] = checks
    result["listening"] = {}
    for n, data in clips.items():
        wav = dest.with_name(f"{dest.stem}-{n:02}.wav")
        if os.path.lexists(wav):
            result["listening"][n] = {"mp3_warning": "WAV name in use. Listen in HTML."}
            continue
        save(wav, data)
        result["listening"][n] = dict(wav=str(wav), **listening_copy(wav, wav_only))
    result.update(engine=engine if keys else "voicevox", revision=revision(engine) if keys else None)
    return result


def save_player(dest, entries, clips, preview):
    base_rate = STANDARD_TEMPO if preview else 1
    rows = []
    for n, (key, style, _) in entries.items():
        data = clips[n]
        duration = inspect(data)["seconds"] / base_rate
        audio = base64.b64encode(data).decode("ascii")
        rows.append(f'<article><header><b>{n:02}　{key.upper()}</b>'
                    f'<span>{html.escape(style)}</span><small>{duration:.1f} 秒</small></header>'
                    f'<audio controls preload="metadata" aria-label="{key}" '
                    f'src="data:audio/wav;base64,{audio}"></audio></article>')
    template = (ASSETS / "player.html").read_text(encoding="utf-8-sig")
    caption = "同梱サンプル" if preview else "新しい台本で合成"
    page = (template.replace("<!--caption-->", caption).replace("<!--voices-->", "".join(rows))
            .replace("<!--base-rate-->", str(base_rate)))
    save(dest, page.encode())
    return dict(html=str(dest), voices=len(rows))


def speak_preset(text, record, tempo):
    # A numeric VOICEVOX speed is an authored preset, including an explicit 1.0.
    speed = record["speed"]
    data = voicevox(text, **{**record, "speed": 1 if speed is None else speed})
    if speed is not None and tempo is None:
        return data
    return pace_wave(data, tempo)


def doctor():
    status = {"voicevox": False, "models_config": {key: (ROOT / "models" / m / "config.json").is_file()
                                                   for key, m in MODELS.items()},
              "qwen_tts_installed": bool(importlib.util.find_spec("qwen_tts")), "torch_cuda": False}
    try:
        status["voicevox"] = json.loads(api("version"))
    except (OSError, ValueError):
        pass
    try:
        import torch
        status["torch_cuda"] = torch.cuda.is_available()
    except (ImportError, OSError):
        pass
    status.update(english_default=route(None, "en", False), english_commercial=route(None, "en", True),
                  ffmpeg=bool(shutil.which("ffmpeg")))
    status["japanese_quality"] = quality.readiness(ROOT)
    status["default_engine"] = DEFAULT_ENGINE
    status["missing"] = {key: missing(key) for key in ENGINES}
    return status


def add_consent_option(parser):
    parser.add_argument("--consent-for", action="append", default=[], type=name, metavar="NAME",
                        help="Confirm this use is covered by the named guest's consent; repeat per profile")


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="task", required=True)
    for task in ("doctor", "speakers", "profiles", "preset", "design", "register", "speak", "check", "cast", "compare", "presets", "preview"):
        p = sub.add_parser(task)
        if task in ("cast", "compare", "speak"):
            add_consent_option(p)
        if task == "cast":
            p.add_argument("label", nargs="?", type=name)
            p.add_argument("--members", nargs="+")
        if task == "preview":
            p.add_argument("label", type=name)
            p.add_argument("--builtins", nargs="+", default=[])
        if task == "compare":
            g = p.add_mutually_exclusive_group(required=True)
            g.add_argument("--cast", type=name)
            g.add_argument("--builtins", nargs="*", metavar="VOICE")
            p.add_argument("--batch-size", type=int, choices=range(1, 7), default=6)
        if task in ("speak", "compare"):
            add_engine(p)
            add_lead_option(p)
            p.add_argument("--comma-pauses", choices=("natural", "keep"), default="natural",
                           help="Shorten matched Japanese comma gaps after pacing, or keep the take")
            p.add_argument("--tempo", type=float, help="Absolute output tempo (1 = unscaled, standard = 1.1)")
        if task in ("design", "speak", "compare"):
            p.add_argument("label", type=name)
            p.add_argument("--text", type=Path, required=True)
            p.add_argument("--device", choices=["cuda:0", "cpu"], default="cpu")
        if task == "design":
            p.add_argument("--brief", type=Path, required=True)
        if task == "preset":
            p.add_argument("label", type=name)
            p.add_argument("--speaker", type=int, required=True)
            p.add_argument("--speed", type=float, help="Store an explicit VOICEVOX engine speed")
            p.add_argument("--pitch", type=float, default=0)
            p.add_argument("--intonation", type=float, default=1)
        if task in ("register", "speak"):
            g = p.add_mutually_exclusive_group(required=True)
            if task == "register":
                p.add_argument("label", type=name)
                g.add_argument("--candidate", type=name)
                p.add_argument("--confirm-storage", action="store_true",
                               help="Speaker explicitly permits storage and reuse of this recording")
            else:
                g.add_argument("--speaker", type=int)
                g.add_argument("--profile", type=name)
                g.add_argument("--builtin")
                g.add_argument("--cast", type=name)
                p.add_argument("--number", type=int)
                p.add_argument("--speed", type=float)
            g.add_argument("--own", type=Path)
            g.add_argument("--authorized", type=Path, help="Recording of a consenting guest speaker")
            p.add_argument("--transcript", type=Path, required=task == "register")
            p.add_argument("--confirm-own", action="store_true")
            p.add_argument("--confirm-consent", action="store_true",
                           help="Guest explicitly permits voice synthesis for the intended purpose")
            p.add_argument("--auditioned", action="store_true", required=task == "register")
        if task == "check":
            p.add_argument("wav", type=Path)
    a = parser.parse_args()
    if a.task in ("speak", "compare"):
        require(0 <= a.lead_in_ms <= 10000, "Lead-in must be 0–10000 ms")
    if getattr(a, "tempo", None) is not None:
        require(0.5 <= a.tempo <= 2, "Output tempo must be 0.5–2.0")
        require(getattr(a, "speed", None) is None, "Choose either output tempo or engine speed")
    if a.task in ("register", "speak"):
        require(bool(a.own) == a.confirm_own, "Use --confirm-own only with your own recording")
        require(bool(a.authorized) == a.confirm_consent, "Use --authorized with --confirm-consent")
        if a.task == "register":
            require(bool(a.authorized) == a.confirm_storage,
                    "Guest registration requires separate --confirm-storage")
    if a.task == "cast":
        if not a.label:
            require(not a.members, "Give the cast a name")
            return sorted(p.stem for p in local("casts", "probe", ".json").parent.glob("*.json"))
        return {f"{n:02}": pair[0] for n, pair in cast(a.label, a.members, consent_for=a.consent_for).items()}
    if a.task == "presets":
        return {f"{n:02}": dict(name=key, style=style) for n, (key, style, _) in bundled().items()}
    if a.task == "preview":
        return compare(a.label, None, None, None, a.builtins)
    if a.task == "compare":
        text = read_text(a.text)
        a.engine = route(a.engine, a.language, a.commercial, text)
        return compare(a.label, a.cast, text, a.device, a.builtins, a.batch_size, a.tempo,
                       engine=a.engine, wav_only=a.wav_only, no_asr=a.no_asr,
                       consent_for=a.consent_for, comma_pauses=a.comma_pauses, lead_in_ms=a.lead_in_ms)
    if a.task == "speak":
        if a.own or a.authorized:
            require(a.auditioned and a.transcript, "Use --auditioned and --transcript")
            require(a.speed is None, "Use --tempo for a recording")
        else:
            require(not (a.auditioned or a.transcript), "Recording options require --own or --authorized")
        require(bool(a.cast) == (a.number is not None), "Use --cast and --number together")
    if a.task == "doctor":
        return doctor()
    if a.task == "speakers":
        return speakers()
    if a.task == "profiles":
        return sorted(p.stem for p in local("profiles", "probe", ".json").parent.glob("*.json"))
    if a.task == "check":
        return inspect(load_audio(a.wav))
    if a.task == "preset":
        path = local("profiles", a.label, ".json")
        require((a.speed is None or 0.5 <= a.speed <= 2) and -0.15 <= a.pitch <= 0.15 and 0 <= a.intonation <= 2,
                "Invalid voice settings")
        identity = speakers().get(str(a.speaker))
        require(identity, "Unknown talk style ID")
        record = dict(source="voicevox", speaker=a.speaker, speed=a.speed, pitch=a.pitch,
                      intonation=a.intonation, identity=identity)
        save(path, json.dumps(record).encode())
        return record
    if a.task == "register":
        path = local("profiles", a.label, ".json")
        src = a.own or a.authorized or local("candidates", a.candidate, ".wav")
        data = load_audio(src)
        info = inspect(data, True)
        source = "authorized" if a.authorized else "own" if a.own else "design"
        record = dict(source=source, transcript=read_text(a.transcript),
                      wav=base64.b64encode(data).decode("ascii"))
        save(path, json.dumps(record).encode())
        return dict(profile=a.label, **info)
    dest = local("candidates" if a.task == "design" else "output", a.label, ".wav")
    require(not dest.exists(), "Choose an unused output name")
    text = read_text(a.text)
    if a.task == "speak":
        a.engine = route(a.engine, a.language, a.commercial, text)
        text = spoken_text(text)
    is_clone = True
    record = {}
    if a.task == "design":
        is_clone = False
        data = qwen(text, a.device, instruction=read_text(a.brief, 500))
    elif a.own or a.authorized:
        reference = load_audio(a.own or a.authorized)
        inspect(reference, True)
        record = {"reference": reference}
        data = pace_wave(clone(a.engine, text, a.device, reference=reference,
                              transcript=read_text(a.transcript)), a.tempo)
    elif a.builtin is not None:
        require(a.speed is None, "Use --tempo for bundled voices")
        _, _, record = next(iter(bundled([a.builtin]).values()))
        data = pace_wave(clone(a.engine, text, a.device, **record), a.tempo)
    elif a.profile or a.cast:
        require(a.speed is None, "Set speed when creating a preset")
        if a.cast:
            members = cast(a.cast)
            require(a.number in members, "No such number in cast")
            _, record = profile(*members[a.number], consent_for=a.consent_for)
        else:
            _, record = profile(a.profile, consent_for=a.consent_for)
        if "reference" in record:
            data = pace_wave(clone(a.engine, text, a.device, **record), a.tempo)
        else:
            is_clone = False
            require(a.engine not in english_backend.MODELS, "VOICEVOX requires Japanese")
            data = speak_preset(text, record, a.tempo)
    else:
        require(a.speed is None or 0.5 <= a.speed <= 2, "Speed outside 0.5–2")
        is_clone = False
        require(a.engine not in english_backend.MODELS, "VOICEVOX requires Japanese")
        data = speak_preset(text, {"speaker": a.speaker, "speed": a.speed}, a.tempo)
    details = {}
    if is_clone:
        original = data
        data, cuts = comma_wave(data, text, a.comma_pauses)
        if cuts:
            before = local("output", a.label, ".before.wav")
            save(before, original)
            details = dict(before=str(before), comma_cuts=cuts)
    if is_clone:
        details.update(engine=a.engine, revision=revision(a.engine))
    else:
        details["engine"] = "design" if a.task == "design" else "voicevox"
    if a.task == "speak":
        data = with_lead(data, a.lead_in_ms)
    info = inspect(data)
    save(dest, data)
    if a.task == "speak":
        if a.engine not in english_backend.MODELS:
            details["quality"] = quality.Inspector(ROOT, no_asr=a.no_asr).check(
                {1: dest}, {1: text}, {1: record.get("reference")})[1]
        details.update(listening_copy(dest, a.wav_only))
    return dict(wav=str(dest), **info, **details)


def load_audio(path):
    require(path.is_file() and path.stat().st_size <= LIMIT, "Expected WAV under 16 MiB")
    return path.read_bytes()


if __name__ == "__main__":
    try:
        print(json.dumps(run(), ensure_ascii=True))
    except FileExistsError:
        sys.exit("Name already used. Choose a new label.")
    except ModuleNotFoundError:
        sys.exit("Missing package. Check the optional backend requirements.")
    except FileNotFoundError:
        sys.exit("File missing. Check the input, profile and model paths.")
    except MemoryError:
        sys.exit("Insufficient memory; retry with --device cpu or a smaller batch.")
    except OSError as exc:
        sys.exit(f"{type(exc).__name__}: check engine availability and local file access")
    except Exception as exc:
        # Do not echo request URLs, transcript text, or model exceptions.
        print(str(exc) if isinstance(exc, InputError)
              else f"{type(exc).__name__}: check inputs, labels and local engine setup", file=sys.stderr)
        sys.exit(1)
