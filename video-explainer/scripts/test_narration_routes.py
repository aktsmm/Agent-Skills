"""Synthetic takes only. No network, credentials, external voice engine or live recording."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import narration as voice
from mix import srt_time

HERE = Path(__file__).resolve().parent
FAKE = """
import math, pathlib, struct, sys, wave
text = pathlib.Path(sys.argv[1]).read_text(encoding='utf-8')
with open('calls', 'a', encoding='utf-8') as calls:
    calls.write(text + '\\n')
if 'fail' in text:
    sys.exit(1)
with wave.open(sys.argv[2], 'wb') as wav:
    wav.setparams((1, 2, 48000, 0, 'NONE', 'not compressed'))
    wav.writeframes(b''.join(struct.pack('<h', int(10000*math.sin(n/12))) for n in range(19200)))
"""


class Routes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name) / "sample's cut"
        self.d.mkdir()
        (self.d / 'my voice.py').write_text(FAKE, encoding='utf-8')
        cmd = json.dumps([sys.executable, '-B', 'my voice.py', '{text_file}', '{out}'])
        self.route = ['synth', '--backend', 'command', '--cmd', cmd, '--voice', 'synthetic', '--factor', '1']
        self.lines = [dict(scene='s', idx=i, key=f's:{i}', tts=t, text=t, batch=f'batch0{i+1}')
                      for i, t in enumerate(['Literal & "words" $x', 'Result'])]
        self.write('lines.json', self.lines)
        self.write('manifest.json', dict(lang='en', pace_factor=1))

    def write(self, name, data):
        (self.d / name).write_text(json.dumps(data), encoding='utf-8')

    def read(self, name):
        return json.loads((self.d / name).read_text(encoding='utf-8'))

    def cli(self, *args, error=None):
        result = subprocess.run([sys.executable, '-B', HERE / 'narration.py', *args, '--work', '.'],
                                cwd=self.d, text=True, encoding='utf-8', capture_output=True, timeout=60)
        self.assertEqual(result.returncode == 0, error is None, result.stderr[-700:])
        if error:
            self.assertIn(error, result.stderr)
        return result.stdout

    def test_local_media_only(self):
        import mix
        from _common import media_info, local_input
        with patch('subprocess.run') as called:
            for read in (media_info, voice.decode, mix.decode):
                for source in ('https://media.example/take.wav', '//server/share/clip.mp4'):
                    with self.assertRaisesRegex(SystemExit, 'local media'):
                        read(source)
            called.assert_not_called()
        self.assertEqual(local_input(self.d / 'lines.json')[:3], ['-protocol_whitelist', 'file', '-i'])

    def test_route_selection(self):
        self.cli('synth', error='--backend')
        with patch.dict(os.environ, {}, clear=True):
            def args(backend, allow=False, host=None):
                return argparse.Namespace(backend=backend, allow_online=allow, approved_host=host)
            for backend in ('edge', 'openai', 'azure'):
                with self.assertRaisesRegex(SystemExit, '--allow-online'):
                    voice.destination(args(backend))
            self.assertEqual(voice.destination(args('voicevox')), 'http://127.0.0.1:50021')
            os.environ['VOICEVOX_URL'] = 'https://speech.example:8443'
            for route in (args('voicevox'), args('voicevox', True, 'speech.example')):
                with self.assertRaises(SystemExit):
                    voice.destination(route)
            self.assertEqual(voice.destination(args('voicevox', True, 'speech.example:8443')),
                             'https://speech.example:8443')
            for value in ('https://api.openai.com.example/v1', 'https://user@api.openai.com',
                          'http://api.openai.com/v1', 'https://api.openai.com/v1?q=1'):
                os.environ['OPENAI_BASE_URL'] = value
                with self.assertRaises(SystemExit):
                    voice.destination(args('openai', True))
            os.environ['AZURE_SPEECH_REGION'] = 'bad/path'
            with self.assertRaises(SystemExit):
                voice.destination(args('azure', True))
            self.assertIsNone(voice.NoRedirect().redirect_request(None))
        self.cli('synth', '--backend', 'command', '--cmd', 'voice {text} {out}', error='No inline text')
        self.assertFalse((self.d / 'raw').exists())

    def test_cached_and_partial(self):
        for values in ('s:0,s:9', 's:0,s:0', ''):
            self.cli(*self.route, '--only', values, error='--only')
        self.assertFalse((self.d / 'calls').exists())
        self.assertIn('Partial sample', self.cli(*self.route, '--only', 's:0'))
        self.cli('fit', '--html', 'unneeded.html', error='Missing, extra')
        self.cli(*self.route, '--only', 's:1')
        logs = self.cli(*self.route)
        self.assertEqual(logs.count('cached'), 2)
        self.assertNotIn('Literal', logs)
        self.assertEqual((self.d / 'calls').read_text(encoding='utf-8').splitlines(),
                         [row['text'] for row in self.lines])
        self.lines[1]['tts'] = 'Different'
        self.write('lines.json', self.lines)
        self.cli(*self.route, '--only', 's:0', error='Unselected audio is stale')
        self.cli('pace', '--factor', '1', error='stale audio')
        self.cli(*self.route, '--only', 's:1')
        self.cli('pace', '--factor', '0.9')
        voice.verified_audio(self.d, self.lines)
        self.assertEqual((self.d / 'calls').read_text(encoding='utf-8').count('Different'), 1)
        (self.d / 'raw/s_00.wav').write_bytes(b'other')
        self.cli('fit', '--html', 'unneeded.html', error='Stale or unverified audio')
        self.cli(*self.route, '--only', 's:1', error='Unselected audio is stale')
        self.cli(*self.route, '--only', 's:0', error='Unverified recording')
        self.assertEqual((self.d / 'raw/s_00.wav').read_bytes(), b'other')

    def test_changed_recording_and_settings(self):
        self.cli('synth', '--backend', 'voicevox', error='Set --voice')
        self.cli(*self.route)
        log = (self.d / 'calls').read_bytes()
        man = self.read('manifest.json')
        self.write('manifest.json', dict(man, voice='new-voice'))
        self.cli('fit', '--html', 'unneeded.html', error='Voice, language or pace')
        self.write('manifest.json', dict(man, pace_factor=0.88))
        self.cli('split', '--audio', 'batch02=unused.wav', error='Changed voice')
        self.cli('fit', '--html', 'unneeded.html', error='Voice, language or pace')
        self.cli('pace', '--factor', '1')
        wav = self.d / 'wav/s_00.wav'
        wav.write_bytes(b'recording')
        self.cli(*self.route, error='Unverified recording')
        self.assertEqual(wav.read_bytes(), b'recording')
        self.assertEqual((self.d / 'calls').read_bytes(), log)

    def test_failure_does_not_resend(self):
        self.lines[0]['tts'] = 'fail'
        self.write('lines.json', self.lines)
        self.cli(*self.route, error='Check the service')
        self.assertEqual((self.d / 'calls').read_text(encoding='utf-8').splitlines(), ['fail'])
        self.assertFalse((self.d / 'audio_lines.json').exists())

    def test_split_and_legacy(self):
        self.cli(*self.route)
        batch = self.d / 'source.wav'
        batch.write_bytes((self.d / 'raw/s_01.wav').read_bytes())
        self.cli('split', '--audio', 'batch02=source.wav', 'batch02=source.wav', error='Duplicate')
        self.cli('split', '--audio', 'batch02=source.wav')
        voice.verified_audio(self.d, self.lines)
        calls = (self.d / 'calls').read_bytes()
        self.cli(*self.route, error='Unverified recording')
        self.assertEqual((self.d / 'calls').read_bytes(), calls)
        rows = self.read('audio_lines.json')
        for row in rows:
            del row['sha256'], row['raw_sha256']
        self.write('audio_lines.json', rows)
        self.cli('pace', '--factor', '1', error='Stale or unverified')
        self.cli('pace', '--factor', '1', '--accept-legacy')
        voice.verified_audio(self.d, self.lines)
        self.assertEqual(srt_time(59.9999), '00:01:00,000')

    def test_motion_cut(self):
        src = (HERE.parent / 'assets/template_engine.html').read_text(encoding='utf-8')
        start, rest = src.split('const SCENES = [', 1)
        html = start + """const SCENES = [{
          id:'s', title:'Group by key', duration:2, hold:0.25,
          narration:[{at:0,text:'Move.'},{at:1,text:'Sum.'}], captions:[],
          draw(ctx,t){ bg(ctx); ctx.fillStyle='#0080ff'; ctx.fillRect(120+100*t,160,240,140); }
        }];""" + rest.split('\n];', 1)[1]
        source = self.d / 'lesson.html'
        source.write_text(html, encoding='utf-8')
        self.cli('prepare', '--html', source, '--lang', 'en', '--factor', '1')
        self.cli(*self.route)
        self.cli('fit', '--html', source, '--keep', '--gap', '0.2', '--tail', '0.3')
        placement = self.read('placement.json')
        self.assertEqual(placement['total'], 2)
        self.assertEqual([line['start'] for line in placement['lines']], [0, 1])
        subprocess.run(['node', HERE / 'render.mjs', 'mp4', source, '--scale', '0.25', '--fps', '30',
                        '--out', 'visual.mp4'], cwd=self.d, capture_output=True, check=True, timeout=90)
        mix = [sys.executable, '-B', HERE / 'mix.py', '--video', 'visual.mp4', '--placement', 'placement.json',
               '--bgm', 'none', '--sfx', 'off', '--out']
        subprocess.run([*mix, 'final.mp4'], cwd=self.d, capture_output=True, check=True, timeout=60)
        captions = (self.d / 'final.srt').read_text(encoding='utf-8')
        self.assertIn('00:00:01,000', captions)
        self.assertIn('Sum.', captions)
        source.write_text(html.replace('Sum.', 'Total.'), encoding='utf-8')
        self.cli('fit', '--html', source, error='HTML narration changed')
        (self.d / 'wav/s_00.wav').write_bytes(b'wrong cut')
        refusal = subprocess.run([*mix, 'stale.mp4'], cwd=self.d, capture_output=True, timeout=60)
        self.assertNotEqual(refusal.returncode, 0)
        self.assertIn(b'changed after fit', refusal.stderr)
        self.assertFalse((self.d / 'stale.mp4').exists())

    def test_duplicate_or_unsafe_scene(self):
        for value in ('../old', 's/old', '..', 'x:y'):
            with self.assertRaises(SystemExit):
                voice.selection([dict(scene=value, idx=0, key=f'{value}:0')])
        with self.assertRaises(SystemExit):
            voice.selection(self.lines * 2)


if __name__ == '__main__':
    unittest.main()
