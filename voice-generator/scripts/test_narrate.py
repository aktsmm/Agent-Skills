"""Offline narration tests. No models, network or external services required."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import wave

import narrate as n
from test_voice import tone
import voice


class NarrationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.jobs = self.root / "jobs"
        self.script = self.root / "dialogue.json"
        self.rows = [{"voice": "voicevox:2", "text": "入口はA。", "reading": "入口はエー。"},
                     {"voice": "voicevox:3", "text": "了解。"}]
        self.enterContext(patch.object(voice, "ROOT", self.root))
        self.speakers = self.enterContext(patch.object(voice, "speakers", return_value={
            "2": ["one", "a"], "3": ["two", "b"]}))
        self.engine = self.enterContext(patch.object(voice, "voicevox", return_value=tone()))

    def run_job(self, *args):
        self.script.write_text(json.dumps(self.rows), encoding="utf-8")
        with patch.object(sys, "argv", ["narrate.py", "--script", str(self.script), *args]):
            return n.run()

    def test_english_asr_number_spelling(self):
        for engine in ("omnivoice", "voxcpm2"):
            cue = dict(engine=engine, text="Starts at nine.", reading="Starts at nine.")
            self.assertEqual(n.score(cue, "Starts at 9")["status"], "match")
            for heard in ("Starts at 19.", "Starts at 8.", "Starts at 90.", "Starts at 9.5."):
                self.assertEqual(n.score(cue, heard)["status"], "review")
            self.assertEqual(cue["reading"], "Starts at nine.")

    def test_english_commercial_rebuild(self):
        self.rows = [{"voice": "02", "text": "Check the time."}, {"voice": "06", "text": "Thanks!"}]
        def render(cues, folder):
            for cue in cues:
                n.clip(folder, cue).write_bytes(tone())
        with patch.object(n, "renderer", return_value=render):
            a = self.run_job("regular", "--tempo", "1", "--wav-only")
            self.assertEqual(a["engines"], ["omnivoice"])
            self.assertNotIn("mp3", a)
            ja = self.run_job("jp", "--from", "regular", "--commercial", "--language", "ja")
            self.assertEqual((ja["engines"], ja["reused"]), (["irodori"], 0))
            with self.assertRaises(voice.InputError):
                self.run_job("unsafe", "--from", "regular", "--commercial", "--redo", "1")
            b = self.run_job("paid", "--from", "regular", "--commercial")
            self.assertEqual((b["engines"], b["reused"]), (["voxcpm2"], 0))
            self.assertTrue(Path(b["wav"]).is_file())
            self.assertEqual(self.run_job("edit", "--from", "paid", "--language", "en")["reused"], 2)

    def test_clone_selection_and_legacy_repair(self):
        self.rows = [{"voice":"02","text":"一文目。"}, {"voice":"06","text":"二文目。"}]
        def render(cues, folder):
            for cue in cues:
                n.clip(folder, cue).write_bytes(tone())
        with patch.object(n, "renderer", return_value=render):
            self.assertEqual(self.run_job("first", "--tempo", "1")["engines"], ["irodori"])
            fast = self.run_job("fast", "--from", "first", "--engine", "pdd")
            self.assertEqual((fast["reused"], fast["engines"]), (0, ["pdd"]))
            self.assertEqual(self.run_job("again", "--from", "fast", "--redo", "2")["reused"], 1)
            doc = json.loads((self.jobs/"again"/"manifest.json").read_bytes())
            self.assertEqual([(c["engine"], c["tempo"]) for c in doc["cues"]], [("pdd", 1)]*2)
            self.assertEqual(self.run_job("new", "--tempo", "1")["engines"], ["irodori"])
            for c in doc["cues"]:
                c.pop("revision")
                c["engine"] = "qwen"
            (self.jobs/"again"/"manifest.json").write_text(json.dumps(doc))
            result = self.run_job("legacy", "--from", "again", "--redo", "1")
            self.assertEqual((result["reused"], result["engines"]), (1, ["qwen"]))
            with self.assertRaises(voice.InputError):
                n.select_engine({1:{"engine":"unknown"}}, None)
            with self.assertRaises(voice.InputError):
                n.select_engine({1:{"engine":"pdd","revision":"old"}}, None)

    def test_inherit_speaker_after_cut_or_insertion(self):
        old = {1:dict(voice="02", text="開始。"), 2:dict(voice="06", text="続き。")}
        self.assertEqual(n.inherited_voice(old, 1, "続き。", 1), "06")
        with self.assertRaises(voice.InputError):
            n.inherited_voice(old, 1, "追加。", 3)
        old[2]["voice"] = "02"
        self.assertEqual(n.inherited_voice(old, 3, "追加。", 3), "02")

    def test_split_preserves_quotes_and_limits(self):
        parts = list(n.split_text("「保存」を選ぶ。「完了！」\n" + "あ"*61 + "。"))
        self.assertEqual(parts, ["「保存」を選ぶ。", "「完了！」", "あ"*60, "あ。"])
        self.assertEqual(list(n.split_text("始めますか！？\nはい。")), ["始めますか！？", "はい。"])

    def test_guest_dialogue_scope(self):
        # 台本だけでは許可を与えられない。配役ごとの指定が必要。
        import base64
        data = json.dumps(dict(source="authorized", transcript="例", wav=base64.b64encode(tone()).decode()))
        for label in ("guest", "partner"):
            voice.save(voice.local("profiles", label, ".json"), data.encode())
        self.rows = [{"voice": "profile:" + key, "text": "例。"} for key in ("guest", "partner")]
        with patch.object(n, "renderer") as renderer:
            with self.assertRaises(voice.InputError):
                self.run_job("test", "--consent-for", "guest")
            renderer.assert_not_called()
        self.assertFalse(self.jobs.exists())
        def render(cues, folder):
            for cue in cues:
                n.clip(folder, cue).write_bytes(tone())

        with patch.object(n, "renderer", return_value=render):
            job = self.run_job("allowed", "--tempo", "1", "--consent-for", "guest",
                               "--consent-for", "partner")
            self.assertEqual(job["cues"], 2)
            self.assertTrue((self.jobs / "allowed" / "audio.wav").is_file())
            with self.assertRaises(voice.InputError):
                self.run_job("reused", "--from", "allowed", "--tempo", "1")

    def test_reading_keeps_display_and_explicit_override(self):
        self.rows[0] = dict(voice="voicevox:2", text="今朝の話です。")
        self.rows[1].update(text="今朝です。", reading="こんちょうです。")
        self.run_job("morning", "--tempo", "1")
        self.assertEqual([c.args[0] for c in self.engine.call_args_list],
                         ["けさの話です。", "こんちょうです。"])
        self.assertIn("今朝の話です。", (self.jobs/"morning"/"captions.srt").read_text(encoding="utf8"))
        result = self.run_job("reuse", "--from", "morning", "--tempo", "1", "--lead-in-ms", "0")
        self.assertEqual((result["reused"], result["seconds"]), (2, 6.2))

    def test_mix_and_subtitles(self):
        result = self.run_job("first", "--pause-ms", "333", "--tempo", "1")
        self.assertEqual(result["seconds"], 6.753)
        self.assertFalse(result["asr"])
        folder = self.jobs / "first"
        self.assertEqual(self.engine.call_args_list[0].args, ("入口はエー。",))
        self.assertEqual(self.engine.call_args_list[1].kwargs["speaker"], 3)
        self.assertEqual((folder / "captions.srt").read_text(encoding="utf-8"),
                         "1\n00:00:00,420 --> 00:00:03,420\n入口はA。\n\n"
                         "2\n00:00:03,753 --> 00:00:06,753\n了解。\n\n")
        with wave.open(str(folder / "audio.wav")) as mix:
            self.assertEqual(mix.readframes(10080), bytes(20160))
            mix.setpos(82080)
            self.assertEqual(mix.readframes(7992), bytes(15984))
        with self.assertRaises(voice.InputError):
            self.run_job("first")

    def test_scene_handoff_keeps_final_audio_and_private_details_separate(self):
        self.rows.append({"voice": "voicevox:2", "text": "最後です。", "pause_ms": 400})
        self.run_job("scenes", "--tempo", "1", "--pause-ms", "333", "--scene-ends", "1", "3")
        folder = self.jobs / "scenes"
        timing = json.loads((folder / "scenes" / "timing.json").read_bytes())
        self.assertEqual(timing["hz"], n.RATE)
        a, b = timing["scenes"]
        self.assertEqual(a["cues"], [dict(text="入口はA。", start=10080, end=82080)])
        self.assertEqual(a["frames"], 90072)
        self.assertEqual(b["cues"][1]["start"], 79992)
        self.assertEqual(b["frames"] - b["cues"][-1]["end"], 9600)
        pieces = []
        for i, part in enumerate((a, b)):
            self.assertEqual(part["file"], f"audio_{i:02d}.wav")
            path = folder / "scenes" / part["file"]
            self.assertEqual(n.hashlib.sha256(path.read_bytes()).hexdigest(), part["sha256"])
            with wave.open(str(path)) as wav:
                pieces.append(wav.readframes(wav.getnframes()))
        with wave.open(str(folder / "audio.wav")) as wav:
            self.assertEqual(b"".join(pieces), wav.readframes(wav.getnframes()))

    def test_invalid_scene_boundaries_stop_before_synthesis(self):
        for bad in (["1"], ["0", "2"], ["2", "2"], ["3", "2"]):
            with self.assertRaisesRegex(voice.InputError, "scene ends"):
                self.run_job("invalid", "--scene-ends", *bad)
        self.engine.assert_not_called()

    def test_long_output_exceeds_single_clip_limit(self):
        self.rows = [self.rows[0]] * 120
        self.assertEqual(self.run_job("long", "--pause-ms", "0", "--tempo", "1")["seconds"], 360.42)
        self.assertGreater((self.jobs / "long" / "audio.wav").stat().st_size, voice.LIMIT)
        self.assertEqual(n.timestamp(24000*3600-1), "01:00:00,000")

    def test_repair_reuses_only_verified_unchanged_cues(self):
        self.run_job("a")
        self.rows[0].update(text="入口はＡ。", pause_ms=400)
        self.assertEqual(self.run_job("b", "--from", "a")["reused"], 2)
        self.rows[0]["reading"] = "いりぐちはエー。"
        self.assertEqual(self.run_job("c", "--from", "b")["reused"], 1)
        self.speakers.return_value["3"][0] = "changed"
        self.assertEqual(self.run_job("d", "--from", "c")["reused"], 1)
        self.assertEqual(self.engine.call_count, 4)
        (self.jobs / "d" / "0001.wav").write_bytes(b"corrupt")
        with self.assertRaisesRegex(voice.InputError, "redo 1"):
            self.run_job("e", "--from", "d")
        self.assertFalse((self.jobs / "e").exists())
        self.assertEqual(self.run_job("e", "--from", "d", "--redo", "1")["reused"], 1)

    def test_invalid_input_before_render(self):
        for row in ({"text": "a\nb"}, {"text": "a", "pause_ms": True}, {"text": "a", "typo": 1},
                    {"text": ""}, {"text": "a"*241}, {"text": "a", "voice": "unknown"}):
            self.rows = [row]
            with self.assertRaises(voice.InputError):
                self.run_job("bad", "--voice", "voicevox:2")
        with self.assertRaises(voice.InputError):
            self.run_job("bad", "--auto-retry")
        self.engine.assert_not_called()

    def test_failed_job_leaves_no_published_files(self):
        self.engine.side_effect = [tone(), tone(silent=True)]
        with self.assertRaisesRegex(voice.InputError, "Silent"):
            self.run_job("bad")
        self.assertEqual(list(self.jobs.iterdir()), [])

    def test_asr_scoring(self):
        cue = self.rows[0]
        for heard in ("入口はａ!", "入口は エー"):
            self.assertEqual(n.score(cue, heard)["status"], "match")
        for heard in ("", "入口はビー。"):
            self.assertEqual(n.score(cue, heard)["status"], "review")

    def test_counter_spelling_and_meaningful_differences(self):
        self.assertEqual(n.normalize("一つ、二つ"), n.normalize("1つ ２つ"))
        self.assertNotEqual(n.normalize("十一つ"), n.normalize("十1つ"))
        self.assertNotEqual(n.normalize("一つ"), n.normalize("2つ"))
        self.assertNotEqual(n.normalize("1.5"), n.normalize("15"))
        self.assertNotEqual(n.normalize("-1"), n.normalize("1"))

    def test_tempo_preserves_pauses_and_sources(self):
        self.run_job("slow")
        with patch.object(n.shutil, "which", return_value="ffmpeg"), patch.object(
                n, "adjust", side_effect=lambda raw, tempo: raw[:len(raw)//2]):
            result = self.run_job("fast", "--from", "slow", "--tempo", "2")
        self.assertEqual(result["reused"], 2)
        self.assertEqual(result["seconds"], 3.62)
        self.assertEqual((self.jobs / "fast" / "0001.wav").read_bytes(), tone())

    def test_default_tempo_applies_to_unpaced_lines_only(self):
        preset = {"speaker": 2, "speed": 1.0, "pitch": 0, "intonation": 1, "identity": ["one", "a"]}
        self.rows[0]["voice"] = "profile:calm"
        with patch.object(voice, "profile", return_value=("digest", preset)):
            self.run_job("standard")
            self.run_job("override", "--tempo", "1.25")
        def factors(label):
            job = json.loads((self.jobs / label / "manifest.json").read_bytes())
            return job["tempo"], [c["tempo"] for c in job["cues"]]
        self.assertEqual(factors("standard"), (1.1, [1, 1.1]))
        self.assertEqual(factors("override"), (1.25, [1.25, 1.25]))

    def test_cue_tempo_reuses_originals_and_retimes_only_the_changed_line(self):
        self.rows.append({"voice": "voicevox:2", "text": "続きです。"})
        self.run_job("base", "--tempo", "1")
        self.rows[1]["tempo"] = 2
        self.engine.reset_mock()
        with patch.object(n.shutil, "which", return_value="ffmpeg"), patch.object(
                n, "adjust", side_effect=lambda raw, factor: raw if factor == 1 else raw[:72000]):
            result = self.run_job("local", "--from", "base", "--tempo", "1")
        self.engine.assert_not_called()
        self.assertEqual(result["reused"], 3)
        out = self.jobs / "local"
        cues = json.loads((out / "manifest.json").read_bytes())["cues"]
        self.assertEqual([c["tempo"] for c in cues], [1, 2, 1])
        self.assertEqual([c["end_frame"]-c["start_frame"] for c in cues], [72000, 36000, 72000])
        self.assertEqual(cues[2]["start_frame"] - cues[1]["end_frame"], 4800)
        self.assertIn("00:00:05,320 --> 00:00:08,320", (out / "captions.srt").read_text(encoding="utf8"))

    def test_cue_tempo_validation_and_dependency(self):
        for bad in (True, None, "1", 0.49, 2.01, float("nan")):
            self.rows[0]["tempo"] = bad
            with self.assertRaisesRegex(voice.InputError, "tempo at cue 1"):
                self.run_job("invalid")
        self.speakers.assert_not_called()
        self.rows[0]["tempo"] = 0.9
        with patch.object(n.shutil, "which", return_value=None):
            with self.assertRaisesRegex(voice.InputError, "FFmpeg"):
                self.run_job("missing", "--tempo", "1")
            self.engine.assert_not_called()
            for row in self.rows:
                row["tempo"] = 1
            self.run_job("unscaled", "--tempo", "1.25")
        self.assertEqual(n.cue_tempo({"preset_paced": True, "tempo": 0.95}, None), 0.95)

    def test_retry_once_only_if_generated_and_improved(self):
        cues = [dict(id=i, engine="qwen", text="青い空", reading="青い空", action="generated")
                for i in range(1, 6)]
        cues[3]["action"] = "reused"
        cues[4]["engine"] = "voicevox"
        for cue in cues:
            n.clip(self.root, cue).write_bytes(tone())
        candidate = tone()[:-4] + bytes(4)

        def retry(rows, path):
            for cue in rows:
                n.clip(path, cue).write_bytes(candidate)

        render = Mock(side_effect=retry)
        with patch.object(n, "transcribe", side_effect=[
                {1: "青い空。", 2: "", 3: "青い", 4: "", 5: ""}, {2: "青い空", 3: "赤"}]) as asr:
            n.review(self.root, cues, True, True, render)
        self.assertEqual(asr.call_count, 2)
        render.assert_called_once()
        self.assertEqual([c["id"] for c in render.call_args.args[0]], [2, 3])
        self.assertEqual(cues[1]["action"], "retried")
        self.assertEqual(n.clip(self.root, cues[1]).read_bytes(), candidate)
        self.assertEqual(n.clip(self.root, cues[2]).read_bytes(), tone())
        self.assertEqual(cues[2]["heard"], "青い")
        self.assertEqual(cues[2]["status"], "review")
