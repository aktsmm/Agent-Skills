"""Offline CLI checks using synthetic daily totals."""
import datetime as dt
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class WeeklyTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "daily.csv"
        self.days = [(dt.date(2024, 2, 15) + dt.timedelta(days=i)).isoformat() for i in range(28)]
        self.rows = [f"{d},{v}" for d, v in zip(self.days, [2]*14 + [10]*7 + [15]*7)]

    def run_csv(self, rows, end=None):
        self.path.write_text("date,views\n" + "\n".join(rows), encoding="utf-8-sig")
        return subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("weekly.py")),
                               str(self.path), "--end", end or self.days[-1]],
                              capture_output=True, text=True)

    def test_disjoint_weeks_and_leap_day(self):
        result = self.run_csv(reversed(self.rows))
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["period"]["views"], 203)
        self.assertEqual(data["previous"]["start"], "2024-02-29")
        self.assertEqual(data["latest"]["views"], 105)
        self.assertEqual((data["change"], data["change_percent"]), (35, 50))

    def test_zero_baseline(self):
        result = self.run_csv([f"{day},0" for day in self.days[:-7]] + self.rows[-7:])
        self.assertIsNone(json.loads(result.stdout)["change_percent"])

    def test_no_report_on_incomplete_or_ambiguous_data(self):
        for rows in (self.rows[1:], self.rows + self.rows[:1],
                     [self.days[0] + ","] + self.rows[1:], [self.days[0] + ",-1"] + self.rows[1:],
                     ["date,views"] + self.rows, ["2024-02-30,1"] + self.rows[1:]):
            with self.subTest(length=len(rows)):
                result = self.run_csv(rows)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(result.stdout)
        self.assertNotEqual(self.run_csv(self.rows, "2024-03-15").returncode, 0)


if __name__ == "__main__":
    unittest.main()
