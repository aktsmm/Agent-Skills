"""Check the listening queue without a model or prerecorded voice."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import wave


class ReviewNarrationTest(unittest.TestCase):
    def test_transcript_matches_do_not_clear_ambiguous_readings(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / 'wav').mkdir()
            (base / 'manifest.json').write_text('{"lang":"ja"}', encoding='utf-8')
            phrases = ['売上', '売上げ', '売り上げ', '売上', '夜空', '遊び方', '一行分', 'ありがとう']
            lines = []
            for n, text in enumerate(phrases, 1):
                stem = f's_{n:02d}'
                lines.append(dict(scene='s', idx=n, key=stem, text=text))
                (base / f'{stem}.txt').write_text('別の語' if n == 5 else text, encoding='utf-8')
                with wave.open(str(base / 'wav' / f'{stem}.wav'), 'wb') as cue:
                    cue.setparams((1, 2, 24000, 0, 'NONE', 'NONE'))
                    cue.writeframes(b'\0\0' * 2400)
            (base / 'lines.json').write_text(json.dumps(lines), encoding='utf-8')
            for flags, expected in [(['--transcripts', base], ['listen'] * 4 + ['FLAG', 'listen', 'listen', 'ok']),
                                    (['--asr', 'none'], ['listen'] * 7 + ['ok'])]:
                output = base / ('queue-' + flags[0] + '.wav')
                subprocess.run([sys.executable, '-B', Path(__file__).with_name('review_narration.py'),
                                '--work', base, '--listen-wav', output, *flags], check=True)
                rows = (base / 'review.md').read_text(encoding='utf-8').splitlines()
                self.assertEqual([r.split('|')[-2].strip() for r in rows if '| s_' in r], expected)
                with wave.open(str(output)) as wav:
                    self.assertGreaterEqual(wav.getnframes(), 7 * 2400)


if __name__ == '__main__':
    unittest.main()
