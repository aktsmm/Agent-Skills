"""Regression checks for new Japanese narration, saved projects and already-paced input."""
import unittest
from argparse import Namespace

from narration import pace_factor, pace_label


class NarrationPaceTests(unittest.TestCase):
    def resolve(self, lang='ja', manifest=None, pace=None, factor=None):
        return pace_factor(Namespace(pace=pace, factor=factor), manifest or {}, lang)

    def test_fresh_project_defaults(self):
        factor, name = self.resolve('ja-JP')
        self.assertEqual((factor, name), (1.1, 'standard'))
        self.assertEqual(pace_label(name, factor), 'standard 1.0x (raw x1.1)')
        for lang in ('en', 'zh-CN', 'ko'):
            self.assertEqual(self.resolve(lang), (0.88, 'normal'))

    def test_saved_numeric_pace_and_legacy_default(self):
        for raw, name in ((0.8, 'slow'), (0.88, 'normal'), (1, 'fast'), (1.15, 'custom')):
            self.assertEqual(self.resolve(manifest={'pace': name, 'pace_factor': raw}), (raw, name))
        self.assertEqual(self.resolve(manifest={'lang': 'ja'}), (0.88, 'normal'))

    def test_explicit_standard_raw_and_legacy_presets(self):
        saved = {'pace': 'normal', 'pace_factor': 0.88}
        self.assertEqual(self.resolve(manifest=saved, pace='standard'), (1.1, 'standard'))
        self.assertEqual(self.resolve(manifest=saved, pace='standard', factor=1), (1, 'custom'))
        self.assertEqual(self.resolve(pace='normal'), (0.88, 'normal'))
        self.assertEqual(self.resolve(pace='fast'), (1.0, 'fast'))
        with self.assertRaises(SystemExit):
            self.resolve(factor=0)


if __name__ == '__main__':
    unittest.main()
