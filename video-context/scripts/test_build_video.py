"""Offline CLI tests using synthetic local media, Pillow, ffmpeg and ffprobe."""
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave

import build_video as build
from add_avatar import scene_inputs


class LessonTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "lesson's samples"
        self.inputs = self.root / "tracks"
        self.inputs.mkdir(parents=True)
        (self.root / "notes").mkdir()
        (self.root / "visuals").mkdir()
        self.data = dict(title="Group", subtitle="Two states", source="Synthetic",
                         opening="Why group these rows?",
                         slides=[dict(heading="Same key", narration="Move.", bullets=["Two", "Four"]),
                                 dict(heading="Sum", narration="Six.", bullets=["Two plus four"])])
        pcm = b"".join(struct.pack("<h", int(6000 * math.sin(i / 9))) for i in range(build.HZ))
        for i in range(3):
            with wave.open(str(self.inputs / f"audio_{i:02d}.wav"), "wb") as wav:
                wav.setparams((1, 2, build.HZ, 0, "NONE", "not compressed"))
                wav.writeframes(pcm)
        self.env = os.environ.copy()
        (self.root / "edge_tts.py").write_text("raise RuntimeError('unexpected network route')", encoding="utf-8")
        self.env["PYTHONPATH"] = str(self.root)
        try:
            build.font(build.FONT_B, 32)
            build.font(build.FONT_R, 32)
        except OSError:
            self.env.update(SLIDE_FONT_BOLD="DejaVuSans-Bold.ttf", SLIDE_FONT_REGULAR="DejaVuSans.ttf")

    def cli(self, *args, success=True):
        (self.root / "notes/script.json").write_text(json.dumps(self.data), encoding="utf-8")
        cmd = [sys.executable, "-B", str(Path(build.__file__).resolve()), "--project", str(self.root), *args]
        result = subprocess.run(cmd, env=self.env, text=True, capture_output=True, timeout=90)
        self.assertEqual(result.returncode == 0, success, result.stderr[-900:])
        return result

    def test_no_implicit_network_or_overwrite(self):
        self.assertIn("--audio-dir", self.cli(success=False).stderr)
        self.assertFalse((self.root / "slides").exists())
        out = self.root / "output"
        out.mkdir()
        keep = out / "final.mp4"
        keep.write_bytes(b"existing")
        self.assertIn("fresh", self.cli("--allow-edge", success=False).stderr)
        self.assertEqual(keep.read_bytes(), b"existing")
        self.assertFalse((self.root / "audio").exists())

    def test_invalid_or_stale_inputs(self):
        self.data["slides"][0]["visual"] = "../old.mp4"
        self.assertIn("without directories", self.cli("--preview", success=False).stderr)
        self.assertFalse((self.root / "slides").exists())
        meta = dict(version=1, hz=build.HZ, scenes=[dict(file="audio_00.wav", sha256="wrong")] * 3)
        (self.inputs / "timing.json").write_text(json.dumps(meta), encoding="utf-8")
        self.assertIn("fingerprint", self.cli("--audio-dir", str(self.inputs), success=False).stderr)
        self.assertFalse((self.root / "output").exists())

    def test_time_rounding(self):
        self.assertEqual(build.stamp(build.HZ * 60 - 1), "00:01:00,000")

    def test_timed_input_and_quiz_header(self):
        self.data["slides"][0].update(term="", hold=1)
        scenes = []
        for i, words in enumerate([["Why group", "these rows?"], ["Move."], ["Six."]]):
            file = self.inputs / f"audio_{i:02d}.wav"
            cues = [dict(start=j*12000, end=j*12000+9600, text=text) for j, text in enumerate(words)]
            scenes.append(dict(file=file.name, sha256=build.digest(file), frames=24000, cues=cues))
        timing = self.inputs / "timing.json"
        timing.write_text(json.dumps(dict(version=1, hz=24000, scenes=scenes)), encoding="utf-8")
        self.cli("--audio-dir", str(self.inputs))
        srt = (self.root / "output/final.srt").read_text(encoding="utf-8")
        self.assertIn("00:00:00,500 --> 00:00:00,900\nthese rows?", srt)
        self.assertIn("00:00:01,000 --> 00:00:01,400\nMove.", srt)
        self.assertIn("00:00:03,000 --> 00:00:03,400\nSix.", srt)
        with build.Image.open(self.root / "slides/slide_01.png") as image:
            self.assertEqual(image.crop((80, 40, 1700, 118)).getcolors(), [(1620 * 78, build.BG)])
        self.data["opening"] = "Wrong version."
        reply = self.cli("--audio-dir", str(self.inputs), "--out", str(self.root / "new"), success=False)
        self.assertIn("disagree", reply.stderr)

    @unittest.skipUnless(shutil.which("ffprobe"), "motion insert requires ffprobe")
    def test_mixed_scene_clock(self):
        path = self.root / "visuals/move.mp4"
        subprocess.run([build.FFMPEG, "-v", "error", "-f", "lavfi", "-i",
                        "color=c=red:s=1920x1080:r=30:d=1", "-c:v", "libx264", str(path)], check=True)
        self.data["slides"][0] = dict(scene_id="motion", visual=path.name, narration="Move.")
        self.cli("--audio-dir", str(self.inputs))
        out = self.root / "output"
        cues = (out / "final.srt").read_text(encoding="utf-8")
        self.assertIn("00:00:00,000 --> 00:00:01,000\nWhy group these rows?", cues)
        self.assertIn("00:00:01,400 --> 00:00:02,400\nMove.", cues)
        self.assertIn("00:00:02,800 --> 00:00:03,800\nSix.", cues)
        info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_type,duration,nb_frames", "-of", "json", str(out / "final.mp4")]))
        streams = {s["codec_type"]: s for s in info["streams"]}
        self.assertEqual(int(streams["video"]["nb_frames"]), 126)
        for key in ("audio", "video"):
            self.assertAlmostEqual(float(streams[key]["duration"]), 4.2, delta=1 / 30)
        # The middle insert must start and end exactly on the caption clock.
        pixels = subprocess.check_output([build.FFMPEG, "-v", "error", "-i", str(out / "final.mp4"),
                         "-vf", "scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
        self.assertEqual([i for i, r in enumerate(pixels[::3]) if r > 200], list(range(42, 84)))
        timeline = json.loads((out / "timeline.json").read_text(encoding="utf-8"))
        self.assertEqual([s["start_frame"] for s in timeline["scenes"]], [0, 42, 84])
        self.assertEqual(timeline["video_sha256"], build.digest(out / "final.mp4"))
        self.assertEqual([frames for _, frames in scene_inputs(self.root)], [42, 42, 42])
        timeline["scenes"][-1]["frames"] += 1
        (out / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Audio duration"):
            scene_inputs(self.root)
        (self.root / "audio/audio_01.wav").write_bytes(b"different version")
        with self.assertRaisesRegex(ValueError, "Stale narration"):
            scene_inputs(self.root)


if __name__ == "__main__":
    unittest.main()
