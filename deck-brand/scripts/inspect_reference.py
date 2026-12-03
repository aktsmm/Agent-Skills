#!/usr/bin/env python3
"""Inspect a reference PPTX before repurposing it (read-only).

Reports slide size, theme colors, major/minor fonts (Latin + East-Asian),
every slide layout with its placeholders, every slide (layout, hidden flag,
title, own <p:bg>, shape count) and existing p14 sections.

Usage:
    python inspect_reference.py <reference-or-template>.pptx [--json]

Part of deck-brand (works on a reference deck or a .pptx template).
Author: yamapan (https://github.com/aktsmm), license: CC BY-NC-SA 4.0.
"""
import argparse
import json
import re
import sys
import zipfile

from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER

P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
P14_NS = "http://schemas.microsoft.com/office/powerpoint/2010/main"


def theme_info(path):
    """Return (colors, fonts) parsed from the first theme part."""
    colors, fonts = {}, {}
    with zipfile.ZipFile(path) as z:
        names = sorted(n for n in z.namelist() if re.match(r"ppt/theme/theme\d+\.xml$", n))
        if not names:
            return colors, fonts
        xml = z.read(names[0]).decode("utf-8", errors="replace")
    scheme = re.search(r"<a:clrScheme[^>]*>(.*?)</a:clrScheme>", xml, re.S)
    if scheme:
        for slot, body in re.findall(r"<a:(dk1|lt1|dk2|lt2|accent\d|hlink|folHlink)>(.*?)</a:\1>", scheme.group(1), re.S):
            m = re.search(r'(?:srgbClr val|lastClr)="([0-9A-Fa-f]{6})"', body)
            colors[slot] = m.group(1).upper() if m else None
    for kind in ("majorFont", "minorFont"):
        m = re.search(rf"<a:{kind}>(.*?)</a:{kind}>", xml, re.S)
        if not m:
            continue
        block = m.group(1)
        latin = re.search(r'<a:latin typeface="([^"]*)"', block)
        ea = re.search(r'<a:ea typeface="([^"]*)"', block)
        jpan = re.search(r'<a:font script="Jpan" typeface="([^"]*)"', block)
        fonts[kind] = {
            "latin": latin.group(1) if latin else None,
            "ea": ea.group(1) if ea else None,
            "jpan": jpan.group(1) if jpan else None,
        }
    return colors, fonts


def used_colors(path, top=10):
    """Most frequent explicit RGB colours drawn in masters, layouts and slides.
    Templates often draw with colours that differ from the theme accents."""
    counts = {}
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if re.match(r"ppt/(slideMasters|slideLayouts|slides)/[^/]+\.xml$", name):
                for val in re.findall(r'<a:srgbClr val="([0-9A-Fa-f]{6})"', z.read(name).decode("utf-8", "replace")):
                    counts[val.upper()] = counts.get(val.upper(), 0) + 1
    return sorted(counts.items(), key=lambda kv: -kv[1])[:top]


def sections(prs):
    out = []
    for sec in prs.part._element.iter(f"{{{P14_NS}}}section"):
        ids = [s.get("id") for s in sec.iter(f"{{{P14_NS}}}sldId")]
        out.append({"name": sec.get("name"), "slide_ids": ids})
    return out


def slide_title(slide):
    for ph in slide.placeholders:
        if ph.placeholder_format.type in (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE) and ph.has_text_frame:
            return ph.text_frame.text
    return ""


def inspect(path):
    prs = Presentation(path)
    colors, fonts = theme_info(path)
    layouts = []
    for i, layout in enumerate(prs.slide_layouts):
        layouts.append({
            "index": i,
            "name": layout.name,
            "placeholders": [
                {"idx": ph.placeholder_format.idx, "type": str(ph.placeholder_format.type), "name": ph.name}
                for ph in layout.placeholders
            ],
        })
    slides = []
    for pos, slide in enumerate(prs.slides, start=1):
        el = slide._element
        slides.append({
            "position": pos,
            "slide_id": slide.slide_id,
            "layout": slide.slide_layout.name,
            "hidden": el.get("show") == "0",
            "own_bg": el.find(f"{{{P_NS}}}cSld/{{{P_NS}}}bg") is not None,
            "shapes": len(slide.shapes),
            "title": slide_title(slide)[:80],
        })
    return {
        "path": path,
        "slide_size_emu": [prs.slide_width, prs.slide_height],
        "theme_colors": colors,
        "theme_fonts": fonts,
        "used_colors": used_colors(path),
        "layouts": layouts,
        "slides": slides,
        "sections": sections(prs),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if not zipfile.is_zipfile(args.path):
        print(f"ERROR: {args.path} is not a PPTX/zip (0-byte stub? wait for the OneDrive sync and copy again)", file=sys.stderr)
        return 2
    info = inspect(args.path)
    if args.json:
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 0
    print(f"slide size (EMU): {info['slide_size_emu']}")
    print("theme colors:", ", ".join(f"{k}={v}" for k, v in info["theme_colors"].items()))
    print("colours actually drawn (count):", ", ".join(f"{c}({n})" for c, n in info["used_colors"]) or "none")
    for kind, f in info["theme_fonts"].items():
        print(f"{kind}: latin={f['latin']} ea={f['ea']} jpan={f['jpan']}")
    print("layouts:")
    for lay in info["layouts"]:
        phs = ", ".join(f"{p['idx']}:{p['type'].split('.')[-1].split(' ')[0]}" for p in lay["placeholders"])
        print(f"  [{lay['index']}] {lay['name']}  ({phs})")
    print("slides (H=hidden, B=own background):")
    for s in info["slides"]:
        flags = ("H" if s["hidden"] else "-") + ("B" if s["own_bg"] else "-")
        print(f"  {s['position']:>3} {flags} id={s['slide_id']} layout={s['layout']} shapes={s['shapes']} title={s['title']!r}")
    print("sections:", [(s["name"], len(s["slide_ids"])) for s in info["sections"]] or "none")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
