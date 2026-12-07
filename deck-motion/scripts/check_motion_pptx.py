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
    WARNs never fail the run;
  * dot wave kept off the footnote: WARN when a dot-wave group (name contains
    "dots") overlaps a text shape that holds a hyperlink (the source line);
  * link hygiene (WARN only): (a) a run without a hyperlink whose text looks like
    a URL, a domain (github.com/..., aka.ms/...) or an @handle (e-mail addresses
    are ignored); (b) a run without a hyperlink coloured with the theme hyperlink
    colour; (c) on a slide that has a hyperlink, a bold non-link run of 12-47 pt
    (kicker / label / heading) in a blue hue - use text or emph instead.

Usage: python check_motion_pptx.py deck.pptx [--json]
Exit code 0 = no FAIL (WARNs allowed), 1 = at least one FAIL.
"""
import argparse
import colorsys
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
# Text that should carry a hyperlink (references/qa.md uses the same patterns).
# re.A keeps \w and \b ASCII-only so 「詳細はgithub.comへ」 still matches.
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", re.A)
LINKLIKE = [re.compile(r"https?://[\w./%?=&#~+:@!*'()-]+", re.A),
            re.compile(r"(?<![\w.])@[A-Za-z0-9_]{3,}", re.A),
            re.compile(r"\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|ms|jp|io|dev)\b(?:/[\w./%?=&#~+-]*)?",
                       re.I | re.A)]
LABEL_PT = (12, 48)   # bold kicker / label / heading sizes checked by rule (c)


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


def dots_overlap_warnings(root):
    """WARN when a dot-wave group's box overlaps a text shape holding a hyperlink."""
    tree = root.find("p:cSld/p:spTree", NS)
    groups = [g for g in tree.iterfind("p:grpSp", NS)
              if "dots" in (g.find("p:nvGrpSpPr/p:cNvPr", NS).get("name") or "").lower()]
    linked = [sp for sp in tree.iterfind("p:sp", NS)
              if sp.find(".//a:rPr/a:hlinkClick", NS) is not None]
    warns = []
    for g in groups:
        gb = bounds(g)
        for sp in linked:
            tb = bounds(sp)
            if gb and tb and gb[0] < tb[2] and tb[0] < gb[2] and gb[1] < tb[3] and tb[1] < gb[3]:
                warns.append(f"dot wave '{g.find('p:nvGrpSpPr/p:cNvPr', NS).get('name')}' overlaps "
                             f"linked text '{sp.find('p:nvSpPr/p:cNvPr', NS).get('name')}' "
                             f"(dots bottom {gb[3] / 914400:.2f} in, text top {tb[1] / 914400:.2f} in)"
                             " - end the dot band >= 0.15 in above the footnote")
    return warns


def linklike(text):
    """URL / domain / @handle fragments in text (e-mail addresses ignored)."""
    text, hits = EMAIL.sub(" ", text), []
    for pat in LINKLIKE:
        hits += pat.findall(text)
        text = pat.sub(" ", text)  # a URL is not reported again as a domain
    return hits


def is_blue(hex_):
    r, g, b = (int(hex_[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hue, light, sat = colorsys.rgb_to_hls(r, g, b)
    return 190 <= hue * 360 <= 250 and sat >= 0.35 and 0.2 <= light <= 0.85


def link_warnings(root, theme):
    """WARN on (a) link-like text without a link, (b) non-link text in the hyperlink
    colour, (c) blue bold labels/headings on a slide that has a link."""
    hlink = theme.get("hlink")
    has_link = root.find(".//a:rPr/a:hlinkClick", NS) is not None
    warns = []
    for sp in root.iterfind(".//p:sp", NS):
        name = sp.find("p:nvSpPr/p:cNvPr", NS).get("name")
        for r in sp.iterfind(".//a:r", NS):
            txt = (r.findtext("a:t", default="", namespaces=NS) or "").strip()
            rpr = r.find("a:rPr", NS)
            if not txt or (rpr is not None and rpr.find("a:hlinkClick", NS) is not None):
                continue
            hits = linklike(txt)
            if hits:
                warns.append(f"link missing: '{', '.join(hits)[:40]}' in {name} looks like a URL / "
                             "domain / @handle - add a link (X @handle -> https://x.com/<handle>)")
            fg = solid_fill(rpr, theme) if rpr is not None else None
            if fg and hlink and fg[0] == hlink:
                warns.append(f"not a link but in the link colour #{hlink}: '{txt[:16]}' in {name}"
                             " - use text / emph")
            elif (fg and has_link and rpr.get("b") == "1" and is_blue(fg[0])
                  and LABEL_PT[0] <= int(rpr.get("sz", "1800")) / 100 < LABEL_PT[1]):
                warns.append(f"blue bold label/heading '{txt[:16]}' in {name} (#{fg[0]}) on a slide"
                             " with a link - use text or emph")
    return warns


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
            warnings += dots_overlap_warnings(root)
            warnings += link_warnings(root, theme)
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
