"""Local checks on Japanese speech before encoding. No network or persistent embeddings."""
import contextlib
import hashlib
import importlib.util
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata

from prepare_quality import RUNTIME


def available(package):
    try:
        return importlib.util.find_spec(package) is not None
    except (ImportError, ValueError):
        return False


def readiness(root):
    folder = root / "models" / RUNTIME
    files = ("model.safetensors", "config.json", "chibi_asr_v2/infer.py", "janome/tokenizer.py")
    missing = [f for f in files if not (folder/f).is_file()]
    missing += [p for p in ("torch", "numpy", "safetensors", "soundfile", "scipy")
                if not available(p)]
    speaker = root / "models" / "0.6B-Base"
    return dict(primary="chibi-asr-v2", beam=1, missing=missing, waveform=True,
                secondary="whisper", whisper_cli=bool(shutil.which("whisper") and shutil.which("ffmpeg")),
                speaker_available=bool(available("qwen_tts") and
                                       all((speaker/f).is_file() for f in ("model.safetensors", "config.json"))))


def default_whisper():
    return Path.home() / ".cache" / "whisper" / "small.pt"


def transcribe(paths, model, language):
    """The local Whisper CLI accepts audio files only, never text from a script."""
    executable = shutil.which("whisper")
    if not (executable and model and model.is_file() and model.suffix == ".pt" and shutil.which("ffmpeg")):
        raise FileNotFoundError("Check local Whisper CLI, .pt weights and FFmpeg")
    results = {}
    keys = list(paths)
    with tempfile.TemporaryDirectory(dir=paths[keys[0]].parent) as tmp:
        for start in range(0, len(keys), 48):
            batch = keys[start:start + 48]
            cmd = [executable, "--model", str(model.resolve()), "--device", "cpu", "--fp16", "False",
                   "--language", language, "--output_dir", tmp, "--output_format", "txt",
                   "--threads", "4", "--verbose", "False", "--temperature", "0",
                   "--temperature_increment_on_fallback", "None", "--condition_on_previous_text", "False"]
            subprocess.run(cmd + [str(paths[k]) for k in batch], check=True, timeout=3600,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for k in batch:
                path = Path(tmp) / (paths[k].stem + ".txt")
                if path.stat().st_size > 65536:
                    raise ValueError("Oversized transcript")
                results[k] = path.read_text(encoding="utf-8-sig").strip()
    return results


def edits(a, b):
    prev = list(range(len(b)+1))
    for i, x in enumerate(a, 1):
        curr = [i]
        for j, y in enumerate(b, 1):
            curr.append(min(curr[-1]+1, prev[j]+1, prev[j-1]+(x != y)))
        prev = curr
    return prev[-1]


DIGITS = str.maketrans("0123456789", "〇一二三四五六七八九")


def numbers(text):
    value = unicodedata.normalize("NFKC", text).translate(DIGITS)
    return re.findall(r"[+−\-]?[〇零一二三四五六七八九十百千万億]+(?:[.点][〇零一二三四五六七八九]+)*",
                      value.replace("−", "-").replace("零", "〇"))


def assess(target, heard, kana):
    desired, actual = kana(target), kana(heard)
    distance = edits(desired, actual)
    numeric = numbers(target) != numbers(heard)
    return dict(heard=heard, distance=distance, number_mismatch=numeric,
                review=not actual or distance >= min(3, max(1, len(desired)//3)) or numeric,
                similarity=round(1-distance/max(1, len(desired), len(actual)), 5))


class Reader:
    def __init__(self, folder):
        sys.path.insert(0, str(folder))
        try:
            import chibi_asr_v2
            from janome.tokenizer import Tokenizer
            self.model = chibi_asr_v2.load(folder, device="cpu")
            self.tokenizer = Tokenizer()
        finally:
            sys.path.remove(str(folder))

    def kana(self, text):
        value = unicodedata.normalize("NFKC", text).translate(DIGITS)
        parts = (t.phonetic if t.phonetic != "*" else t.surface for t in self.tokenizer.tokenize(value))
        return re.sub(r"""[\s。、，,.!?！？「」『』（）()…・'"]""", "", "".join(parts)).casefold().translate(
            {n:n+96 for n in range(0x3041, 0x3097)})

    def recognize(self, x):
        from scipy.signal import resample_poly
        audio = resample_poly(x, 2, 3).astype("float32")
        return self.model.recognize(audio, beam=1, fillers=True).text.strip()


@contextlib.contextmanager
def cpu_threads():
    import torch
    old = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        yield
    finally:
        torch.set_num_threads(old)


class Inspector:
    def __init__(self, root, model=None, no_asr=False):
        self.root = root
        self.model = model or default_whisper()
        self.reader = self.speaker = None
        self.no_asr = no_asr
        self.ready = readiness(root)

    def speaker_result(self, key, reference, x):
        if not reference:
            return {"status": "no_reference"}
        if not self.ready["speaker_available"]:
            return {"status": "unavailable"}
        try:
            if self.speaker is None:
                from speaker_check import Speaker
                self.speaker = Speaker(self.root / "models" / "0.6B-Base")
            return self.speaker.evaluate(key, reference, x)
        except Exception as exc:
            # A missing optional encoder must never reject an otherwise valid take.
            return {"status": "unavailable", "reason": type(exc).__name__}

    def check(self, paths, texts, references):
        """Keys identify cues. Return warnings separately from retry decisions."""
        unavailable = [p for p in self.ready["missing"] if p in ("numpy", "scipy", "soundfile", "torch")]
        if unavailable:
            return self.unchecked(paths, ", ".join(unavailable))
        try:
            return self._inspect(paths, texts, references)
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            return self.unchecked(paths, type(exc).__name__)

    @staticmethod
    def unchecked(paths, reason):
        return {k: dict(wave={"flags": [], "status": "unchecked"}, status="unchecked",
                        speaker={"status": "unavailable"}, primary=None, secondary=None,
                        error="inspection_unavailable", reason=reason) for k in paths}

    def _inspect(self, paths, texts, references):
        from speaker_check import resample
        from wave_checks import inspect_audio
        results, pending = {}, {}
        with cpu_threads():
            if not self.no_asr and not self.ready["missing"] and self.reader is None:
                self.reader = Reader(self.root / "models" / RUNTIME)
            for key, path in paths.items():
                x = resample(path.read_bytes())
                wave = inspect_audio(x, 24000)
                ref = references.get(key)
                speaker = self.speaker_result(hashlib.sha256(ref).digest() if ref else None, ref, x)
                result = dict(wave=wave, speaker=speaker, status="unchecked", primary=None, secondary=None)
                results[key] = result
                if wave["flags"]:
                    result["status"] = "review"
                if self.no_asr:
                    continue
                if self.reader is None:
                    result["error"] = "chibi_unavailable"
                    continue
                primary = assess(texts[key], self.reader.recognize(x), self.reader.kana)
                result["primary"] = primary
                result["status"] = "match"
                if primary["review"] or wave["flags"]:
                    result["status"] = "review"
                    pending[key] = path
            if pending:
                try:
                    heard = transcribe(pending, self.model, "ja")
                except (OSError, ValueError, subprocess.SubprocessError) as exc:
                    for key in pending:
                        results[key].update(error="whisper_unavailable", reason=type(exc).__name__)
                else:
                    for key in pending:
                        results[key]["secondary"] = assess(texts[key], heard[key], self.reader.kana)
        return results


def retry_needed(check):
    return bool(check["primary"] and check["primary"]["review"] and
                check["secondary"] and check["secondary"]["review"])
