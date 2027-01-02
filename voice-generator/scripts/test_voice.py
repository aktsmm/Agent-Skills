"""Run with python -m unittest discover -s scripts in this skill."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import wave

import voice


def tone(silent=False):
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setparams((1, 2, 24000, 0, "NONE", ""))
        w.writeframes((b"\0\0" if silent else b"\0\x10\0\xf0") * (72000 if silent else 36000))
    return out.getvalue()


class TestVoice(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        root = patch.object(voice, "ROOT", self.home / ".voice-generator")
        root.start()
        self.addCleanup(root.stop)
        self.line = self.home / "line.txt"
        self.line.write_text("短い文です。", encoding="utf8")
        self.wav = self.home / "tone.wav"
        self.wav.write_bytes(tone())

    def cli(self, *args):
        return subprocess.run([sys.executable, voice.__file__, *args], capture_output=True,
                              env=dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home)),
                              timeout=15)

    def call(self, *args):
        if args[0] in ("speak", "compare") and "--engine" not in args:
            args = (*args, "--engine", "qwen")
        with patch.object(sys, "argv", ["voice.py", *map(str, args)]):
            return voice.run()

    def test_english_routing_and_exports(self):
        self.assertEqual(voice.route(None, None, False, "Azureを使う。"), "irodori")
        self.assertEqual(voice.route(None, "en", False), "omnivoice")
        self.assertEqual(voice.route("voxcpm2", "en", False), "voxcpm2")
        with self.assertRaises(voice.InputError):
            voice.route("omnivoice", "en", True)
        self.line.write_text("Good morning.", encoding="utf8")
        argv = ["voice.py", "speak", "demo", "--builtin", "02", "--text", str(self.line),
                "--commercial", "--tempo", "1"]
        with patch.object(sys, "argv", argv), patch.object(voice, "clone", return_value=tone()):
            result = voice.run()
        self.assertEqual(result["engine"], "voxcpm2")
        wav = Path(result["wav"])
        before = wav.read_bytes()
        if voice.shutil.which("ffmpeg"):
            mp3 = Path(result["mp3"])
            content = mp3.read_bytes()
            self.assertTrue(content)
            self.assertIn("mp3_warning", voice.listening_copy(wav))
            self.assertEqual(mp3.read_bytes(), content)
        with patch.object(voice.shutil, "which", return_value=None):
            self.assertIn("mp3_warning", voice.listening_copy(wav))
        self.assertEqual(before, wav.read_bytes())

    def test_real_cli(self):
        result = self.cli("check", self.wav)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["seconds"], 3)
        self.assertFalse(voice.ROOT.exists())

    def test_new_clone_default_and_fast(self):
        for label, options, expected in (("normal", [], "irodori"), ("fast", ["--engine","pdd"], "pdd"),
                                         ("again", [], "irodori")):
            argv = ["voice.py", "speak", label, "--builtin", "02", "--text", str(self.line),
                    "--tempo", "1", *options]
            with patch.object(sys, "argv", argv), patch.object(voice, "Cloner") as model:
                model.return_value.batch.return_value = iter([tone()])
                result = voice.run()
                model.assert_called_once_with(expected, "cpu")
                self.assertEqual(result["engine"], expected)
        with patch.object(voice, "load_model") as qwen, self.assertRaises(voice.InputError):
            voice.Cloner("pdd", "cpu")
        qwen.assert_not_called()

    def test_bad_wav(self):
        for bad in (tone(True), tone()[:-200], b""):
            with self.assertRaises((ValueError, EOFError)):
                voice.inspect(bad)

    def test_single_reading_defaults_to_standard_and_preserves_raw_override(self):
        args = ["--builtin", "kei", "--text", self.line]
        with patch.object(voice, "qwen", return_value=tone()):
            self.call("speak", "standard", *args)
            self.call("speak", "raw", *args, "--tempo", 1, "--lead-in-ms", 0)
        standard = (self.home / ".voice-generator/output/standard.wav").read_bytes()
        self.assertEqual(standard, voice.with_lead(voice.pace_wave(tone(), 1.1), 420))
        self.assertEqual((self.home / ".voice-generator/output/raw.wav").read_bytes(), tone())

    def test_unapproved(self):
        for flags in ([], ["--auditioned"], ["--confirm-own"]):
            self.assertNotEqual(self.cli("register", "test", "--own", self.wav,
                                         "--transcript", self.line, *flags).returncode, 0)
        self.assertFalse(voice.ROOT.exists())

    def test_path(self):
        for label in ("../oops", "con", "a/b", "bad.txt", "lpt1"):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                self.call("speak", label, "--speaker", "1", "--text", self.line)
        (self.home / ".git").mkdir()
        with self.assertRaises(voice.InputError):
            voice.local("output", "test", ".wav")

    def test_single_take(self):
        # 単発の合成ではプロファイルを作らず、未確認の音声をモデルに渡さない。
        args = ("speak", "trial", "--text", self.line, "--tempo", "1")
        flags = ("--own", self.wav, "--transcript", self.line, "--confirm-own", "--auditioned")
        with patch.object(voice, "qwen", return_value=tone()) as model:
            for bad in (flags[:-1], flags[:-2] + flags[-1:], flags[:2] + flags[-2:],
                        ("--builtin", "02", "--confirm-own"), flags + ("--speed", "1")):
                with self.assertRaises(voice.InputError):
                    self.call(*args, *bad)
            self.wav.write_bytes(tone(True))
            with self.assertRaises(voice.InputError):
                self.call(*args, *flags)
            model.assert_not_called()
            self.wav.write_bytes(tone())
            result = self.call(*args, *flags)
            model.assert_called_once_with("短い文です。", "cpu", reference=tone(), transcript="短い文です。")
            self.assertEqual(Path(result["wav"]).read_bytes(), voice.with_lead(tone(), 420))
            self.assertFalse((voice.ROOT / "profiles").exists())

    def test_recorder(self):
        import record
        # マイクを開かず、入力の識別と保存境界を確認する。
        listing = b'"Mic" (audio)\n"Camera" (video)\n"USB" (audio)\n"USB" (audio)'
        with patch.object(subprocess, "CREATE_NO_WINDOW", 0, create=True), \
                patch.object(subprocess, "run", return_value=Mock(stderr=listing)):
            self.assertEqual(record.microphones("ffmpeg"), ["Mic"])
        raw = tone()[44:]
        for bad in (raw[:-2], bytes(len(raw))):
            with self.assertRaises(voice.InputError):
                record.save_take(bad)
        self.assertFalse(voice.ROOT.exists())
        path, info = record.save_take(raw)
        self.assertEqual(info["seconds"], 3)
        self.assertEqual(path.read_bytes(), tone())
        self.assertNotEqual(record.save_take(raw)[0], path)

    def test_guest_permissions(self):
        # 合成トーンだけで、単発・登録・再利用の許可を個別に検査する。
        raw = ("--authorized", self.wav, "--transcript", self.line, "--auditioned")
        trial = ("speak", "trial", "--text", self.line, "--tempo", "1")
        with patch.object(voice, "qwen", return_value=tone()) as model:
            for bad in (raw, raw + ("--confirm-own",), raw[:-1] + ("--confirm-consent",)):
                with self.assertRaises(voice.InputError):
                    self.call(*trial, *bad)
            model.assert_not_called()
            self.call(*trial, *raw, "--confirm-consent")
            self.assertEqual(self.call("profiles"), [])
            for flags in (("--confirm-consent",), ("--confirm-storage",)):
                with self.assertRaises(voice.InputError):
                    self.call("register", "guest", *raw, *flags)
            self.call("register", "guest", *raw, "--confirm-consent", "--confirm-storage")
            consent = ("--consent-for", "guest")
            with self.assertRaises(voice.InputError):
                self.call("cast", "guests", "--members", "1=guest")
            self.call("cast", "guests", "--members", "1=guest", *consent)
            model.reset_mock()
            for route in (("--profile", "guest"), ("--cast", "guests", "--number", "1")):
                for flags in ((), ("--consent-for", "other")):
                    with self.assertRaises(voice.InputError):
                        self.call("speak", "retry", *route, "--text", self.line, *flags)
            with patch.object(voice, "load_model") as load:
                with self.assertRaises(voice.InputError):
                    self.call("compare", "pair", "--cast", "guests", "--text", self.line)
                load.assert_not_called()
            model.assert_not_called()
            self.call("speak", "approved", "--profile", "guest", "--text", self.line, *consent)
            self.assertEqual(model.call_args.kwargs["reference"], tone())

    def test_own_and_collision(self):
        args = ("register", "sample", "--own", self.wav, "--transcript", self.line,
                "--confirm-own", "--auditioned")
        self.call(*args)
        self.assertEqual(self.call("profiles"), ["sample"])
        self.line.write_text("別の文章。", encoding="utf8")
        with self.assertRaises(FileExistsError):
            self.call(*args)
        with patch.object(voice, "qwen", return_value=tone()) as q:
            self.call("speak", "another", "--profile", "sample", "--text", self.line)
            q.assert_called_once_with("別の文章。", "cpu", reference=tone(), transcript="短い文です。")

    def test_design_contract(self):
        with patch.object(voice, "qwen", return_value=tone()) as q:
            self.call("design", "alpha", "--brief", self.line, "--text", self.line)
            self.assertEqual(self.call("profiles"), [])
            self.call("register", "guide", "--candidate", "alpha", "--transcript",
                      self.line, "--auditioned")
            self.line.write_text("次の文。", encoding="utf8")
            self.call("speak", "again", "--profile", "guide", "--text", self.line)
            self.assertEqual(q.call_args.kwargs["reference"], tone())
            self.assertEqual(q.call_args.args[0], "次の文。")

    def test_reject_before_engine(self):
        with patch.object(voice, "api") as api:
            with self.assertRaises(voice.InputError):
                self.call("preset", "bad", "--speaker", "2", "--speed", "nan")
            api.assert_not_called()

    def test_qwen_adapter_offline(self):
        for model in voice.MODELS.values():
            path = voice.ROOT / "models" / model
            path.mkdir(parents=True)
            (path / "config.json").write_text("{}")
        torch, sf, q = Mock(), Mock(), Mock()
        sf.read.return_value = ("samples", 24000)
        sf.write.side_effect = lambda buf, *args, **kwargs: buf.write(tone())
        load = q.Qwen3TTSModel.from_pretrained
        model = load.return_value
        model.generate_voice_design.return_value = (["sample"], 24000)
        model.generate_voice_clone.return_value = (["sample"], 24000)
        with patch.dict(sys.modules, torch=torch, soundfile=sf, qwen_tts=q), patch.dict(os.environ):
            self.assertEqual(voice.qwen("文", "cpu", instruction="穏やか"), tone())
            self.assertEqual(os.environ["HF_HUB_OFFLINE"], "1")
            self.assertEqual(Path(load.call_args.args[0]).name, "1.7B-VoiceDesign")
            model.generate_voice_design.assert_called_once_with(
                text="文", language="Japanese", instruct="穏やか")
            self.assertEqual(voice.qwen("次", "cpu", reference=tone(), transcript="文"), tone())
            self.assertEqual(Path(load.call_args.args[0]).name, "0.6B-Base")
            model.generate_voice_clone.assert_called_once_with(
                text="次", language="Japanese", ref_audio=("samples", 24000), ref_text="文")
            torch.cuda.is_available.return_value = False
            with self.assertRaises(voice.InputError):
                voice.qwen("次", "cuda:0", instruction="穏やか")

    def test_cast_cli(self):
        self.call("register", "guide", "--own", self.wav, "--transcript", self.line,
                  "--confirm-own", "--auditioned")
        result = self.cli("cast", "group", "--members", "06=guide")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"06": "guide"})
        self.assertEqual(self.call("cast"), ["group"])
        self.assertEqual(self.call("cast", "group"), {"06": "guide"})
        with patch.object(voice, "qwen", return_value=tone()) as engine:
            self.call("speak", "take", "--cast", "group", "--number", "6", "--text", self.line)
            self.assertEqual(engine.call_args.kwargs["reference"], tone())
        with self.assertRaises(FileExistsError):
            self.call("cast", "group", "--members", "7=guide")
        self.assertEqual(self.call("cast", "group"), {"06": "guide"})

    def test_cast_rejections(self):
        with patch.object(voice, "speakers", return_value={"2": ["A", "normal"]}):
            for label in ("left", "right"):
                self.call("preset", label, "--speaker", "2")
        for group in (["02=left", "2=right"], ["1=left", "5=left"], ["0=right"]):
            with self.assertRaises(voice.InputError):
                self.call("cast", "bad", "--members", *group)
        self.assertEqual(self.call("cast"), [])
        self.call("cast", "group", "--members", "8=right", "1=left")
        path = voice.local("profiles", "left", ".json")
        path.write_bytes(path.read_bytes() + b" ")
        with patch.object(voice, "voicevox") as engine:
            with self.assertRaises(voice.InputError):
                self.call("compare", "bad", "--cast", "group", "--text", self.line)
            engine.assert_not_called()
            self.assertFalse((voice.ROOT / "output").exists())

    def test_morning_reading_and_lead_validation(self):
        self.line.write_text("今朝の話。", encoding="utf8")
        with patch.object(voice, "qwen", return_value=tone()) as model:
            args = ("speak", "morning", "--builtin", "02", "--text", self.line, "--tempo", 1)
            with self.assertRaises(voice.InputError):
                self.call(*args, "--lead-in-ms", -1)
            model.assert_not_called()
            self.call(*args)
            self.assertEqual(model.call_args.args[0], "けさの話。")
        self.assertEqual(voice.spoken_text("今朝、今朝方。今朝日新聞を読む。"), "けさ、今朝方。今朝日新聞を読む。")

    def test_comparison(self):
        with patch.object(voice, "speakers", return_value={"2": ["A", "normal"]}):
            for label in ("left", "right"):
                self.call("preset", label, "--speaker", "2")
        self.call("cast", "group", "--members", "8=right", "1=left")
        with patch.object(voice, "voicevox", side_effect=[tone(), tone(True)]):
            with self.assertRaises(voice.InputError):
                self.call("compare", "test", "--cast", "group", "--text", self.line)
        self.assertFalse((voice.ROOT / "output").exists())
        with patch.object(voice, "voicevox", return_value=tone()):
            result = self.call("compare", "test", "--cast", "group", "--text", self.line)
        html = Path(result["html"]).read_text(encoding="utf8")
        self.assertEqual(html.count("data:audio/wav"), 2)
        self.assertLess(html.index("08　RIGHT"), html.index("01　LEFT"))
        self.assertNotIn("短い文です。", html)

    def test_bundled_clean_install(self):
        result = self.cli("presets")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(list(json.loads(result.stdout)), ["02", "06", "07", "05", "09", "10"])
        self.assertFalse(voice.ROOT.exists())
        preview = self.cli("preview", "pair", "--builtins", "MIO", "06")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        page = Path(json.loads(preview.stdout)["html"]).read_text(encoding="utf8")
        self.assertLess(page.index("05　MIO"), page.index("06　REN"))
        self.assertEqual(page.count("data:audio/wav"), 2)
        self.assertIn("const baseRate=Number('1.1')", page)
        self.assertFalse((voice.ROOT / "profiles").exists())

    def test_bundled_never_reads_private_namesake(self):
        self.call("register", "kei", "--own", self.wav, "--transcript", self.line,
                  "--confirm-own", "--auditioned")
        with patch.object(voice, "qwen", return_value=tone()) as engine:
            self.call("speak", "first", "--builtin", "02", "--text", self.line)
            self.assertEqual(engine.call_args.kwargs["reference"],
                             (voice.ASSETS / "voices" / "kei.wav").read_bytes())
            self.call("speak", "second", "--profile", "kei", "--text", self.line)
            self.assertEqual(engine.call_args.kwargs["reference"], tone())
        with self.assertRaises(voice.InputError):
            self.call("preview", "bad", "--builtins", "kei", "2")
        with self.assertRaises(voice.InputError):
            self.call("preview", "bad", "--builtins", "03")
        self.assertFalse((voice.ROOT / "output" / "bad.html").exists())

    def test_tampered_sample(self):
        folder = self.home / "assets" / "voices"
        folder.mkdir(parents=True)
        (folder / "catalog.json").write_bytes((voice.ASSETS / "voices" / "catalog.json").read_bytes())
        (folder / "kei.wav").write_bytes(tone())
        with patch.object(voice, "ASSETS", folder.parent), self.assertRaises(voice.InputError):
            self.call("preview", "bad")
        self.assertFalse(voice.ROOT.exists())

    def test_batch_limit(self):
        model = Mock()
        model.generate_voice_clone.return_value = (["a", "b"], 24000)
        sf = Mock()
        sf.read.return_value = ("samples", 24000)
        with patch.object(voice, "load_model", return_value=model), patch.dict(
                sys.modules, soundfile=sf), patch.object(voice, "encode_wave", return_value=tone()):
            result = self.call("compare", "six", "--text", self.line, "--builtins", "--batch-size", 2)
        self.assertEqual(result["voices"], 6)
        self.assertEqual(model.generate_voice_clone.call_count, 3)

    def test_voicevox_talk_styles(self):
        # 新旧の話し声を残し、歌唱用や未知のスタイルを選ばない。
        styles = [{"id": 1, "name": "legacy"}]
        for i, kind in enumerate(("talk", "streaming_talk", "sing", "singing_teacher", "unknown"), 2):
            styles.append({"id": i, "name": kind, "type": kind})
        response = json.dumps([{"name": "A", "styles": styles}]).encode()
        with patch.object(voice, "api", return_value=response):
            self.assertEqual(voice.speakers(), {"1": ["A", "legacy"], "2": ["A", "talk"],
                                                "3": ["A", "streaming_talk"]})

    def test_changed_speaker(self):
        with patch.object(voice, "speakers", return_value={"2": ["A", "normal"]}):
            self.call("preset", "guide", "--speaker", "2")
        with patch.object(voice, "speakers", return_value={"2": ["B", "normal"]}):
            with self.assertRaises(voice.InputError):
                self.call("speak", "other", "--profile", "guide", "--text", self.line)
        self.assertFalse((voice.ROOT / "output").exists())


if __name__ == "__main__":
    unittest.main()
