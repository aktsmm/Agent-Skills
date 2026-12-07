#!/usr/bin/env python3
"""check_motion_pptx.py - static QA for a motion deck (never plays it).

Checks, per slide:
  * the .pptx reloads in python-pptx;
  * every slide XML part is well-formed;
  * transition kind (morph / other / none) and, for Morph, that a "!!" shape
    name is shared with the previous slide (otherwise Morph has nothing to pair);
  * p:timing present, effect count, every animated spid exists on the slide,
    looping effects (repeatCount="indefinite");
  * East-Asian font (a:ea) set on every run that holds Japanese text;
  * text contrast: each run against its own shape fill, else the topmost filled
    shape under the text box centre, else the slide background (hyperlinks use the
    theme hyperlink colour). WARN below 4.5:1, or below 3:1 for text >= 28 pt.
    WARNs never fail the run.

Usage: python check_motion_pptx.py deck.pptx [--json]
Exit code 0 = no FAIL (WARNs allowed), 1 = at least one FAIL.
"""
import argparse
import json
import re
import sys
import zipfile

from lxml import etree
from pptx import Presentation

from deck_theme import blend, contrast

NS = {"p": "http://schemas.openxmlformats.org/presentationml/2006/main",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
      "p159": "http://schemas.microsoft.com/office/powerpoint/2015/09/main"}
JA = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uff00-\uffef]")
BODY_MIN, LARGE_MIN, LARGE_PT = 4.5, 3.0, 28
SCHEME_ALIAS = {"tx1": "dk1", "bg1": "lt1", "tx2": "dk2", "bg2": "lt2"}


def theme_colours(z):
    """Colour scheme of the first theme part as {'dk1': 'RRGGBB', ..., 'hlink': ...}."""
    names = sorted(n for n in z.namelist() if re.fullmatch(r"ppt/theme/theme\d+\.xml", n))
    out = {}
    scheme = etree.fromstring(z.read(names[0])).find(".//a:clrScheme", NS) if names else None
    for el in (scheme if scheme is not None else []):
        srgb, sysc = el.find("a:srgbClr", NS), el.find("a:sysClr", NS)
        val = srgb.get("val") if srgb is not None else (sysc.get("lastClr") if sysc is not None else None)
        if val:
            out[etree.QName(el).localname] = val.upper()
    return out


def solid_fill(parent, theme):
    """(hex, alpha) of the solid fill directly under `parent`, or None."""
    sf = parent.find("a:solidFill", NS) if parent is not None else None
    if sf is None or not len(sf):
        return None
    el = sf[0]
    kind = etree.QName(el).localname
    if kind == "srgbClr":
        hex_ = el.get("val", "").upper()
    elif kind == "schemeClr":
        hex_ = theme.get(SCHEME_ALIAS.get(el.get("val"), el.get("val")))
    else:
        hex_ = None
    if not hex_:
        return None
    alpha = el.find("a:alpha", NS)
    return hex_, (int(alpha.get("val")) / 100000 if alpha is not None else 1.0)


def bounds(sp):
    off, ext = sp.find(".//a:xfrm/a:off", NS), sp.find(".//a:xfrm/a:ext", NS)
    if off is None or ext is None:
        return None
    x, y = int(off.get("x")), int(off.get("y"))
    return x, y, x + int(ext.get("cx")), y + int(ext.get("cy"))


def contrast_warnings(root, theme):
    """(lowest ratio, warnings) for the text runs of one slide."""
    bg = solid_fill(root.find("p:cSld/p:bg/p:bgPr", NS), theme)
    slide_bg = bg[0] if bg else theme.get("lt1", "FFFFFF")
    filled, warns, lowest = [], [], None
    for sp in root.find("p:cSld/p:spTree", NS):
        if etree.QName(sp).localname != "sp":
            continue  # groups (dot wave), pictures and connectors are decoration
        box = bounds(sp)
        under = slide_bg
        if box:
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            for fb, colour in reversed(filled):
                if fb[0] <= cx <= fb[2] and fb[1] <= cy <= fb[3]:
                    under = colour
                    break
        own = solid_fill(sp.find("p:spPr", NS), theme)
        backdrop = blend(own[0], own[1], under) if own else under
        if own and box:
            filled.append((box, backdrop))
        name = sp.find("p:nvSpPr/p:cNvPr", NS).get("name")
        for r in sp.iterfind(".//a:r", NS):
            txt = (r.findtext("a:t", default="", namespaces=NS) or "").strip()
            rpr = r.find("a:rPr", NS)
            if not txt or rpr is None:
                continue
            fg = solid_fill(rpr, theme)
            if rpr.find("a:hlinkClick", NS) is not None and theme.get("hlink"):
                fg = (theme["hlink"], 1.0)  # PowerPoint draws links in the theme colour
            if fg is None:
                continue
            ratio = contrast(blend(fg[0], fg[1], backdrop), backdrop)
            need = LARGE_MIN if int(rpr.get("sz", "1800")) / 100 >= LARGE_PT else BODY_MIN
            lowest = ratio if lowest is None else min(lowest, ratio)
            if ratio < need:
                warns.append(f"low contrast {ratio:.2f}:1 (< {need}) '{txt[:16]}' in {name}: "
                             f"#{fg[0]} on #{backdrop}")
    return lowest, warns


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
        theme = theme_colours(z)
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
            lowest, warnings = contrast_warnings(root, theme)
            status = "FAIL" if issues else ("WARN" if warnings else "PASS")
            ok &= not issues
            rows.append({"slide": i, "status": status, "transition": trans, "effects": effects,
                         "looping": loops, "morph_names": sorted(bang), "issues": issues,
                         "min_contrast": round(lowest, 2) if lowest else None,
                         "warnings": warnings})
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
                  f"morph_names={r.get('morph_names')} min_contrast={r.get('min_contrast')} "
                  f"{'; '.join(r['issues'])}")
            for w in r.get("warnings", []):
                print(f"  WARN {w}")
        print("OVERALL:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
