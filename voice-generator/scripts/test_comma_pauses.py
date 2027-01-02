"""Offline PCM and timing checks. Synthetic fixtures only."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

from comma_pauses import shorten
import narrate
import voice


def sound(ms):
    return b"\0\x10\0\xf0" * (12*ms)


def gap(ms):
    return bytes(48*ms)


def wav(raw):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setparams((1, 2, 24000, 0, "NONE", ""))
        w.writeframes(raw)
    return buf.getvalue()


LINE = "まず、確認します。"
PCM = sound(400) + gap(600) + sound(900)


class Commas(unittest.TestCase):
    def test_threshold_and_boundaries(self):
        for ms in (200, 390, 400, 600, 950, 1500):
            with self.subTest(ms=ms):
                start = gap(500) + sound(400)
                end = sound(900) + gap(700)
                data, cuts = shorten(start + gap(ms) + end, LINE)
                self.assertEqual(data, start + gap(250 if 400 <= ms < 950 else ms) + end)
                self.assertEqual(len(cuts), int(400 <= ms < 950))

    def test_sentence_and_contrast(self):
        raw = PCM + gap(650) + sound(350) + gap(740) + sound(900)
        data, cuts = shorten(raw, LINE + "でも、違います。")
        self.assertEqual(data, sound(400) + gap(250) + sound(900) + gap(650)
                         + sound(350) + gap(350) + sound(900))
        self.assertEqual([c["removed_ms"] for c in cuts], [350, 390])

    def test_uncertain_or_protected(self):
        for line in ("まず。確認します。", "まず、待ち、確認します。", "まず、確認しますか？",
                     "一秒間、待ちます。", "まず、「確認」します。", "案内、", "、案内"):
            self.assertEqual(shorten(PCM, line), (PCM, []))
        self.assertEqual(shorten(gap(1200), LINE), (gap(1200), []))
        self.assertEqual(shorten(PCM + gap(500) + sound(200), LINE)[1], [])

    def test_quiet_breath_not_removed(self):
        breath = b"\x60\0" * 2400
        raw = sound(400) + gap(250) + breath + gap(250) + sound(900)
        data, _ = shorten(raw, LINE)
        self.assertIn(breath, data)
        self.assertEqual(data.count(breath), 1)

    def test_only_missing_quiet_is_added(self):
        for ms in (0, 167, 419, 420, 810):
            padded = voice.with_lead(wav(gap(ms) + PCM), 420)
            self.assertEqual(padded, wav(gap(max(420, ms)) + PCM))
            self.assertEqual(voice.with_lead(padded, 420), padded)
        self.assertEqual(voice.lead_frames(sound(100), 48000, 420), 20160)

    def test_existing_and_new_jobs(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(voice, "ROOT", Path(tmp)):
            script = Path(tmp)/"lines.json"
            script.write_text(json.dumps([dict(text=LINE, pause_ms=320),
                                          dict(text=LINE, comma_pauses="keep")]), encoding="utf8")
            args = ["--script", str(script), "--tempo", "1", "--lead-in-ms", "0", "--voice", "02", "--scene-ends", "1", "2"]
            def render(cues, folder):
                for c in cues:
                    narrate.clip(folder, c).write_bytes(wav(PCM))
            with patch.object(narrate, "renderer", return_value=render), \
                    patch.object(sys, "argv", ["narrate.py", "first", *args]):
                self.assertEqual(narrate.run()["comma_cuts"], 1)
            root = Path(tmp)/"jobs"/"first"
            doc = json.loads((root/"manifest.json").read_text(encoding="utf8"))
            a, b = doc["cues"]
            self.assertEqual(a["end_frame"], 1550*24)
            self.assertEqual(b["start_frame"], 1870*24)
            self.assertEqual(b["end_frame"], 3770*24)
            self.assertEqual(a["paced_frames"], 1900*24)
            self.assertEqual(a["comma_cuts"][0]["removed_ms"], 350)
            self.assertIn("00:00:01,870 --> 00:00:03,770", (root/"captions.srt").read_text(encoding="utf8"))
            self.assertEqual((root/"0001.wav").read_bytes(), wav(PCM))
            with wave.open(str(root/"scenes/audio_00.wav")) as w:
                self.assertEqual(w.getnframes(), 1870*24)
            with patch.object(narrate, "renderer", return_value=lambda cues, folder: self.assertFalse(cues)), \
                    patch.object(sys, "argv", ["narrate.py", "restored", "--from", "first",
                                               "--comma-pauses", "keep", *args]):
                info = narrate.run()
            self.assertEqual((info["reused"], info["comma_cuts"]), (2, 0))
            self.assertEqual((root.parent/"restored/audio.wav").read_bytes(), wav(PCM+gap(320)+PCM))

    def test_speak_keeps_comparison(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(voice, "ROOT", Path(tmp)):
            p = Path(tmp)/"line.txt"
            p.write_text(LINE, encoding="utf8")
            with patch.object(voice, "qwen", return_value=wav(PCM)), \
                    patch.object(sys, "argv", ["voice.py", "speak", "demo", "--engine", "qwen", "--builtin", "02",
                                               "--text", str(p), "--tempo", "1"]):
                info = voice.run()
            self.assertEqual(Path(info["before"]).read_bytes(), wav(PCM))
            self.assertEqual(Path(info["wav"]).read_bytes(), wav(gap(420)+sound(400)+gap(250)+sound(900)))
