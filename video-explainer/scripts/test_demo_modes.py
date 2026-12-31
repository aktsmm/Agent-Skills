"""Offline smoke test of the screencast path and three delivery modes.

Run directly with the renderer's dependencies. No live recording, TTS or upload.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from _common import ffmpeg_or_exit, media_info

HERE = Path(__file__).resolve().parent


class Delivery(unittest.TestCase):
    def test_demo(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            ff = ffmpeg_or_exit()

            def run(*args, ok=True):
                result = subprocess.run(args, cwd=d, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                        timeout=100)
                self.assertEqual(result.returncode == 0, ok, (result.stdout + result.stderr)[-900:])
                return result.stdout

            # Two known screen states. Source audio must not leak into the output.
            run(ff, '-v', 'error', '-f', 'lavfi', '-i', 'color=red:s=320x180:r=24:d=1',
                '-f', 'lavfi', '-i', 'color=blue:s=320x180:r=24:d=1',
                '-f', 'lavfi', '-i', 'sine=frequency=880:duration=2',
                '-filter_complex', '[0:v][1:v]concat=n=2:v=1:a=0[v]', '-map', '[v]', '-map', '2:a',
                '-pix_fmt', 'yuv420p', 'clip.mp4')
            src = (HERE.parent / 'assets/template_engine.html').read_text(encoding='utf8')
            before, rest = src.split('const SCENES = [', 1)
            after = rest.split('\n];', 1)[1]
            html = before + """const SCENES = [{
              id:'sample', title:'Result', duration:2, narration:[], captions:[],
              media:[{id:'clip',src:'clip.mp4',from:0,start:0,rate:1}],
              draw(ctx,t){bg(ctx);media(ctx,'clip',160,90,1600,900);}
            }];""" + after
            (d / 'demo.html').write_text(html, encoding='utf8')
            run('node', HERE / 'render.mjs', 'mp4', 'demo.html', '--out', 'silent.mp4',
                '--scale', '0.25', '--fps', '24')
            raw = media_info(str(d / 'silent.mp4'))
            self.assertFalse(raw.get('acodec'))
            self.assertEqual(raw['fps'], 24)
            self.assertAlmostEqual(raw['duration'], 2, delta=0.05)
            for stamp, channel in [('0.25', 0), ('1.5', 2)]:
                frame = run(ff, '-v', 'error', '-ss', stamp, '-i', 'silent.mp4',
                            '-vf', 'crop=40:40', '-frames:v', '1', '-pix_fmt', 'rgb24',
                            '-f', 'rawvideo', '-')
                rgb = np.frombuffer(frame, np.uint8).reshape(-1, 3).mean(axis=0)
                self.assertGreater(rgb[channel], 180, rgb)
                self.assertLess(rgb[2 - channel], 70, rgb)
            mix = [sys.executable, '-B', HERE / 'mix.py', '--video', 'silent.mp4', '--out']
            run(*mix, 'music.mp4', '--music-only', '--bgm', 'pad')
            self.assertFalse((d / 'music.srt').exists())
            run(*mix, 'bad.mp4', '--music-only', '--bgm', 'none', ok=False)
            run(*mix, 'bad.mp4', '--music-only', '--placement', 'x', ok=False)
            self.assertFalse((d / 'bad.mp4').exists())
            run(ff, '-v', 'error', '-f', 'lavfi', '-i', 'sine=frequency=440:duration=1',
                '-ar', '48000', 'cue.wav')
            cue = dict(key='demo', file='cue.wav', start=0.25, dur=1, text='Result')
            def placement(*lines):
                (d / 'p.json').write_text(json.dumps(dict(lines=lines)), encoding='utf8')

            placement(cue)
            run(*mix, 'bad.mp4', '--placement', 'p.json', ok=False)
            cue['sha256'] = hashlib.sha256((d / 'cue.wav').read_bytes()).hexdigest()
            placement(cue, dict(cue, key='overlap', start=0.8))
            run(*mix, 'bad.mp4', '--placement', 'p.json', ok=False)
            placement(cue)
            (d / 'old.srt').write_bytes(b'preserve')
            run(*mix, 'old.mp4', '--placement', 'p.json', ok=False)
            run(*mix, 'bad.mp4', '--placement', 'p.json', '--srt', 'bad.mp4', ok=False)
            run(*mix, 'music.mp4', '--placement', 'p.json', ok=False)
            (d / 'old_part00.mp4').write_bytes(b'original')
            run(*mix, 'old.mp4', '--music-only', '--split-mb', '1', ok=False)
            self.assertEqual((d / 'old.srt').read_bytes(), b'preserve')
            self.assertEqual((d / 'old_part00.mp4').read_bytes(), b'original')
            self.assertFalse((d / 'old.mp4').exists() or (d / 'bad.mp4').exists())
            run(*mix, 'voice.mp4', '--placement', 'p.json', '--bgm', 'none', '--sfx', 'off')
            self.assertIn('Result', (d / 'voice.srt').read_text(encoding='utf8'))
            for name in ('voice.mp4', 'music.mp4'):
                info = media_info(str(d / name))
                self.assertEqual(info['acodec'], 'aac')
                self.assertAlmostEqual(info['duration'], 2, delta=0.06)
                pcm = run(ff, '-v', 'error', '-i', name, '-vn', '-ac', '1', '-f', 'f32le', '-')
                self.assertGreater(np.max(np.abs(np.frombuffer(pcm, '<f4'))), 0.005)


if __name__ == '__main__':
    unittest.main()
