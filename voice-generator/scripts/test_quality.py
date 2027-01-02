"""Offline routing checks. No personal voices, weights or network."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import narrate
import quality
from test_voice import tone


class QualityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.paths = {i: self.folder/f"{i:04}.wav" for i in range(1, 5)}
        for p in self.paths.values():
            p.write_bytes(tone())
        self.texts = dict.fromkeys(self.paths, "青い空です")
        self.q = quality.Inspector(self.folder)
        self.q.ready["missing"] = []
        self.q.reader = Mock()
        self.q.reader.kana = lambda x: x
        self.q.reader.recognize.return_value = "青い空です"
        self.wave = self.enterContext(patch("wave_checks.inspect_audio", return_value={"flags": []}))
        self.asr = self.enterContext(patch("quality.transcribe"))

    def test_only_wave_or_reading_triggers_whisper(self):
        self.wave.side_effect = [{"flags": v} for v in ([], ["gap"], [], [])]
        self.q.reader.recognize.side_effect = ["青い空です", "青い空です", "緑の海", "青い空です"]
        self.asr.return_value = {2: "青い空です", 3: "青い空です"}
        with patch.object(self.q, "speaker_result", return_value={"status": "warning"}):
            rows = self.q.check(self.paths, self.texts, {})
        self.assertEqual(list(self.asr.call_args.args[0]), [2, 3])
        self.assertEqual([r["status"] for r in rows.values()], ["match", "review", "review", "match"])
        self.assertFalse(any(quality.retry_needed(r) for r in rows.values()))
        self.assertEqual(rows[1]["speaker"]["status"], "warning")

    def test_no_asr_keeps_wave_checks(self):
        self.q.no_asr = True
        rows = self.q.check(self.paths, self.texts, {})
        self.assertEqual(self.wave.call_count, 4)
        self.assertTrue(all(r["status"] == "unchecked" for r in rows.values()))
        self.asr.assert_not_called()
        self.q.reader.recognize.assert_not_called()

    def test_missing_secondary(self):
        self.q.reader.recognize.return_value = ""
        self.asr.side_effect = FileNotFoundError
        rows = self.q.check(self.paths, self.texts, {})
        self.assertTrue(all(r["error"] == "whisper_unavailable" and r["status"] == "review"
                            and not quality.retry_needed(r) for r in rows.values()))

    def test_missing_primary_never_runs_full_whisper(self):
        self.q.reader = None
        for missing in ("config.json", "torch"):
            self.q.ready["missing"] = [missing]
            rows = self.q.check(self.paths, self.texts, {})
            self.assertTrue(all(r.get("error") and r["status"] == "unchecked" for r in rows.values()))
        self.asr.assert_not_called()

    def test_number_change(self):
        for before, after in (("三枚です", "五枚です"), ("バージョン1.5です", "バージョン15です"),
                              ("設定値は-1です", "設定値は1です")):
            self.assertTrue(quality.assess(before, after, lambda s: s)["review"])
        self.assertEqual(quality.numbers("三枚です"), quality.numbers("3枚です"))

    def test_default_beam(self):
        import numpy as np
        reader = quality.Reader.__new__(quality.Reader)
        reader.model = Mock()
        reader.model.recognize.return_value.text = "テスト"
        self.assertEqual(reader.recognize(np.zeros(24000)), "テスト")
        self.assertEqual(reader.model.recognize.call_args.kwargs, {"beam": 1, "fillers": True})
        self.assertEqual(len(reader.model.recognize.call_args.args[0]), 16000)

    def test_retry_only_confirmed_new_clones(self):
        cues = [dict(id=i, voice="a", engine="irodori", reading=text, action="generated")
                for i, text in self.texts.items()]
        cues[2]["action"] = "reused"
        cues[3]["engine"] = "voicevox"
        self.q.reader.recognize.side_effect = ["青い空です", "赤い車", "赤い車", "赤い車", "青い空です"]
        self.asr.return_value = {i: "赤い車" for i in (2, 3, 4)}
        def render(rows, folder):
            self.assertEqual([r["id"] for r in rows], [2])
            narrate.clip(folder, rows[0]).write_bytes(tone())
        with patch.object(self.q, "speaker_result", return_value={"status": "warning"}):
            narrate.review_japanese(self.folder, cues, {"a": {}}, self.q, True, render)
        self.assertEqual(self.asr.call_count, 1)
        self.assertEqual([c["action"] for c in cues], ["generated","retried","reused","generated"])
        self.assertEqual(narrate.quality_summary(cues)["speaker_warnings"], [1,2,3,4])
        self.assertEqual(cues[1]["status"], "match")
        self.assertTrue(cues[1]["retry"]["selected"])


if __name__ == "__main__":
    unittest.main()
