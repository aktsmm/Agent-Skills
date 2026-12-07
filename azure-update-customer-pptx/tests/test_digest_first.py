from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pptx import Presentation
from pptx.util import Emu, Pt

SKILL_ROOT = Path(__file__).resolve().parents[1]
DIGEST_DIR = SKILL_ROOT / "scripts" / "python" / "digest_first"
CLASSIFY = DIGEST_DIR / "classify_updates.py"
FINALIZE = DIGEST_DIR / "finalize_deck.py"

CLASSIFY_CONFIG = {
    "appendixRules": [
        {"pattern": r"IoT Hub", "label": "IoT"},
        {"pattern": r"Databricks", "label": "Unused service"},
    ],
    "retirementStaysAppendix": ["Unused service"],
    "priority1Pattern": r"Virtual Machines|Azure Monitor",
}


def run(script: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(script), *args], capture_output=True, text=True, encoding="utf-8", check=False
    )


def add_text(slide, text, left, top, width, height, size=12):
    box = slide.shapes.add_textbox(Emu(left), Emu(top), Emu(width), Emu(height))
    box.text_frame.text = text
    for run_ in box.text_frame.paragraphs[0].runs:
        run_.font.size = Pt(size)
    return box


def add_card(slide, label, body, left, top):
    box = add_text(slide, label, left, top, 2600000, 900000, size=10)
    paragraph = box.text_frame.add_paragraph()
    paragraph.text = body
    for run_ in paragraph.runs:
        run_.font.size = Pt(11)


def build_deck(path: Path, details: list[dict]) -> None:
    prs = Presentation()
    blank = prs.slide_layouts[6]

    cover = prs.slides.add_slide(blank)
    add_text(cover, "Cover", 500000, 500000, 4000000, 600000)
    cover.notes_slide.notes_text_frame.text = "cover notes"

    toc = prs.slides.add_slide(blank)
    add_text(toc, "目次", 500000, 300000, 3000000, 400000)

    points = prs.slides.add_slide(blank)
    add_text(points, "UPDATE Points", 500000, 300000, 3000000, 400000)

    for d in details:
        s = prs.slides.add_slide(blank)
        add_text(s, d["title"], 300000, 200000, 6000000, 400000, size=20)
        add_text(s, d["sub"], 300000, 700000, 6000000, 400000)
        add_text(s, d["status"], 7500000, 100000, 900000, 300000)
        add_card(s, "誰に関係するか", "運用担当者", 300000, 1400000)
        add_card(s, "嬉しい点", d["benefit"], 3100000, 1400000)
        add_text(s, d["region"], 8500000, 6300000, 600000, 300000)
        s.notes_slide.notes_text_frame.text = (
            f"【原題】\n{d['orig']}\n【分類】\n{d['category']}（{d['status']}）／{d.get('placement', '本編')}\n"
            f"【掲載日】\n{d['posted']}\n【発表元】\nhttps://example.invalid/?id={d['id']}\n【根拠】\nofficial"
        )
        if d.get("hidden"):
            s._element.set("show", "0")

    end = prs.slides.add_slide(blank)
    add_text(end, "以上", 1000000, 2000000, 4000000, 800000, size=30)
    end.notes_slide.notes_text_frame.text = "end notes"
    prs.save(path)


DETAILS = [
    {"id": "1", "title": "VM の新機能", "sub": "sub", "status": "GA", "benefit": "何もしなくても効く",
     "region": "東日本・西日本対応", "orig": "Virtual Machines new", "category": "インフラ", "posted": "2026-12-01"},
    {"id": "2", "title": "別の機能", "sub": "sub", "status": "Preview", "benefit": "使える",
     "region": "日本：未提供（現時点）", "orig": "Other preview", "category": "その他", "posted": "2026-12-02"},
    {"id": "3", "title": "参考情報", "sub": "sub", "status": "GA", "benefit": "参考",
     "region": "グローバル", "orig": "Reference", "category": "その他", "posted": "2026-12-03", "hidden": True,
     "placement": "Appendix"},
]
FEATURED = {
    "max": 10,
    "perCategory": 3,
    "trendPoints": 3,
    "trends": [{"name": "trend", "re": "Virtual Machines"}],
    "official": "never-matches-xyz",
    "noAction": "何もしなくても",
}


class ClassifyTests(unittest.TestCase):
    def test_rules_retirement_and_carryover(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            updates = [
                {"id": "a", "title": "Azure Monitor change", "products": []},
                {"id": "b", "title": "IoT Hub feature", "products": []},
                {"id": "c", "title": "Retirement: IoT Hub API", "products": []},
                {"id": "d", "title": "Retirement: Databricks runtime", "products": []},
                {"id": "e", "title": "Unrelated service", "products": []},
            ]
            (work / "updates_all.json").write_text(json.dumps(updates), encoding="utf-8")
            (work / "carryover.json").write_text(
                json.dumps([{"id": "z", "title": "carried", "placement": "weekly", "priority": 1}, {"id": "a"}]),
                encoding="utf-8",
            )
            config = work / "config.json"
            config.write_text(json.dumps(CLASSIFY_CONFIG), encoding="utf-8")
            result = run(CLASSIFY, "--work", str(work), "--config", str(config))
            self.assertEqual(result.returncode, 0, result.stderr)
            rows = {r["id"]: r for r in json.loads((work / "classify.json").read_text(encoding="utf-8"))}
            self.assertEqual((rows["a"]["place"], rows["a"]["priority"], rows["a"]["hidden"]), ("weekly", 1, False))
            self.assertEqual((rows["b"]["place"], rows["b"]["hidden"]), ("appendix", True))
            self.assertEqual((rows["c"]["place"], rows["c"]["priority"]), ("weekly", 1))
            self.assertEqual(rows["d"]["place"], "appendix")
            self.assertEqual((rows["e"]["place"], rows["e"]["priority"], rows["e"]["hidden"]), ("weekly", 2, True))
            self.assertEqual(rows["z"]["title"], "carried")
            self.assertEqual(len(rows), 6)


class FinalizeTests(unittest.TestCase):
    def finalize(self, tmp: Path, deck: Path, out: Path, **overrides):
        featured = tmp / "featured.json"
        featured.write_text(json.dumps({**FEATURED, **overrides}), encoding="utf-8")
        return run(
            FINALIZE, "--deck", str(deck), "--featured", str(featured), "--meeting", "2026-12-08", "--out", str(out)
        )

    @staticmethod
    def sections(path: Path) -> list[tuple[str, int]]:
        ns = {
            "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
            "p14": "http://schemas.microsoft.com/office/powerpoint/2010/main",
        }
        root = Presentation(path).part._element
        return [
            (sec.get("name"), len(sec.findall(".//p14:sldId", ns)))
            for sec in root.findall(".//p14:section", ns)
        ]

    def test_default_order_featured_selection_and_idempotency(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            deck = tmp / "in.pptx"
            build_deck(deck, DETAILS)
            out = tmp / "out.pptx"
            result = self.finalize(tmp, deck, out)
            self.assertEqual(result.returncode, 0, result.stderr)
            summary = json.loads(result.stdout)
            # The unavailable Preview and the hidden Appendix item are not featured.
            self.assertEqual([f[0] for f in summary["featured"]], ["1"])
            names = [n for n, _ in self.sections(out)]
            self.assertEqual(
                names, ["表紙", "注目のアップデート", "目次", "Weekly Topics", "UPDATE Points", "Appendix", "裏表紙"]
            )
            self.assertEqual(dict(self.sections(out))["注目のアップデート"], 2)

            again = tmp / "again.pptx"
            self.assertEqual(self.finalize(tmp, out, again).returncode, 0)
            self.assertEqual(self.sections(again), self.sections(out))
            self.assertEqual(len(Presentation(again).slides), len(Presentation(out).slides))

    def test_points_first_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            deck = tmp / "in.pptx"
            build_deck(deck, DETAILS)
            out = tmp / "out.pptx"
            result = self.finalize(tmp, deck, out, sectionOrder="points-first")
            self.assertEqual(result.returncode, 0, result.stderr)
            names = [n for n, _ in self.sections(out)]
            self.assertLess(names.index("UPDATE Points"), names.index("Weekly Topics"))

    def test_fails_without_detail_slides(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            deck = tmp / "in.pptx"
            build_deck(deck, [])
            result = self.finalize(tmp, deck, tmp / "out.pptx")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("No detail slides", result.stderr)


if __name__ == "__main__":
    unittest.main()
