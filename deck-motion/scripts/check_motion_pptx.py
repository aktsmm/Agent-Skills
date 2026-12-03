#!/usr/bin/env python3
"""check_motion_pptx.py - static QA for a motion deck (never plays it).

Checks, per slide:
  * the .pptx reloads in python-pptx;
  * every slide XML part is well-formed;
  * transition kind (morph / other / none) and, for Morph, that a "!!" shape
    name is shared with the previous slide (otherwise Morph has nothing to pair);
  * p:timing present, effect count, every animated spid exists on the slide,
    looping effects (repeatCount="indefinite");
  * East-Asian font (a:ea) set on every run that holds Japanese text.

Usage: python check_motion_pptx.py deck.pptx [--json]
Exit code 0 = all checks pass, 1 = at least one FAIL.
"""
import argparse
import json
import re
import sys
import zipfile

from lxml import etree
from pptx import Presentation

NS = {"p": "http://schemas.openxmlformats.org/presentationml/2006/main",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
      "p159": "http://schemas.microsoft.com/office/powerpoint/2015/09/main"}
JA = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uff00-\uffef]")


def slide_parts(z):
    names = [n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
    return sorted(names, key=lambda n: int(re.search(r"(\d+)", n.rsplit("/", 1)[1]).group(1)))


def check(path):
    rows, ok = [], True
    try:
        prs = Presentation(path)
        n_slides = len(prs.slides)
    except Exception as e:  # noqa: BLE001
        return False, [{"slide": 0, "status": "FAIL", "issues": [f"python-pptx reload failed: {e}"]}]
    with zipfile.ZipFile(path) as z:
        prev_names = set()
        for i, part in enumerate(slide_parts(z), 1):
            issues = []
            try:
                root = etree.fromstring(z.read(part))
            except etree.XMLSyntaxError as e:
                rows.append({"slide": i, "status": "FAIL", "issues": [f"XML not well-formed: {e}"]})
                ok = False
                continue
            names = {el.get("name") for el in root.iterfind(".//p:cNvPr", NS)}
            ids = {el.get("id") for el in root.iterfind(".//p:cNvPr", NS)}
            morph = bool(root.findall(".//p159:morph", NS))
            trans = "morph" if morph else ("other" if root.find(".//p:transition", NS) is not None else "none")
            bang = {n for n in names if n and n.startswith("!!")}
            if morph and i > 1 and not (bang & prev_names):
                issues.append("Morph slide shares no '!!' shape name with previous slide")
            timing = root.find("p:timing", NS)
            effects = loops = 0
            if timing is not None:
                for ctn in timing.iterfind(".//p:cTn[@presetClass]", NS):
                    effects += 1
                    if ctn.get("repeatCount") == "indefinite":
                        loops += 1
                for t in timing.iterfind(".//p:spTgt", NS):
                    if t.get("spid") not in ids:
                        issues.append(f"animation targets missing spid {t.get('spid')}")
            for r in root.iterfind(".//a:r", NS):
                txt = r.findtext("a:t", default="", namespaces=NS)
                if JA.search(txt) and r.find("a:rPr/a:ea", NS) is None:
                    issues.append(f"Japanese run without a:ea: {txt[:20]}")
                    break
            status = "FAIL" if issues else "PASS"
            ok &= not issues
            rows.append({"slide": i, "status": status, "transition": trans, "effects": effects,
                         "looping": loops, "morph_names": sorted(bang), "issues": issues})
            prev_names = names
    if len(rows) != n_slides:
        ok = False
        rows.append({"slide": 0, "status": "FAIL", "issues": ["slide count mismatch"]})
    return ok, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pptx")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    ok, rows = check(a.pptx)
    if a.json:
        print(json.dumps({"passed": ok, "slides": rows}, ensure_ascii=False, indent=2))
    else:
        for r in rows:
            print(f"slide {r['slide']}: {r['status']} transition={r.get('transition')} "
                  f"effects={r.get('effects')} looping={r.get('looping')} "
                  f"morph_names={r.get('morph_names')} {'; '.join(r['issues'])}")
        print("OVERALL:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
