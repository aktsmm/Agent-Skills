#!/usr/bin/env python3
"""check_theme_contrast.py - contrast check for a theme token set (step 0).

Run it on every palette before the user sees it: a fixed preset, a palette
derived from a free-text description, or one mapped from the user's template.

Rules (references/themes.md):
  text, muted, accent, accent2, link, emph  vs bg and vs surface  >= 4.5:1
  chart colours vs surface (bars, lines)                           >= 3.0:1
  link == emph    -> FAIL (emphasis would look like a link)
  link == accent  -> WARN (accent is used as text for kickers / headings)
  emph missing    -> WARN (add a green-family emph that differs from link)

Usage:
    python check_theme_contrast.py light-clean
    python check_theme_contrast.py theme.json     # explicit keys, or {"preset": ..., overrides}
    python check_theme_contrast.py theme.json --json
Exit code 0 = no FAIL (WARNs allowed), 1 = at least one FAIL.
"""
import argparse
import json
import sys
from pathlib import Path

from deck_theme import PRESETS, contrast, resolve_theme

TEXT_KEYS = ("text", "muted", "accent", "accent2", "link", "emph")
TEXT_MIN, CHART_MIN = 4.5, 3.0


def load(arg):
    if arg in PRESETS:
        return resolve_theme({"preset": arg})
    theme = json.loads(Path(arg).read_text(encoding="utf-8"))
    return resolve_theme(theme.get("deck", {}).get("theme", theme))  # a whole scene spec works too


def hexval(v):
    return v.lstrip("#").upper()


def evaluate(theme):
    rows = []
    surface = hexval(theme.get("surface", theme["bg"]))
    for key in TEXT_KEYS:
        if not theme.get(key):
            continue
        for under_name, under in (("bg", hexval(theme["bg"])), ("surface", surface)):
            ratio = contrast(hexval(theme[key]), under)
            rows.append({"pair": f"{key} on {under_name}", "ratio": round(ratio, 2),
                         "min": TEXT_MIN, "pass": ratio >= TEXT_MIN})
    for i, colour in enumerate(theme.get("chart", []), 1):
        ratio = contrast(hexval(colour), surface)
        rows.append({"pair": f"chart[{i}] on surface", "ratio": round(ratio, 2),
                     "min": CHART_MIN, "pass": ratio >= CHART_MIN})
    link, emph, accent = (hexval(theme[k]) if theme.get(k) else None for k in ("link", "emph", "accent"))
    if link and emph and link == emph:
        rows.append({"pair": "link == emph", "pass": False,
                     "note": "emphasis colour must differ from the link colour"})
    if link and accent and link == accent:
        rows.append({"pair": "link == accent", "pass": True, "warn": True,
                     "note": "accent is used as text; pick a distinct link colour, or use text/emph "
                             "for headings on slides with a link"})
    if not emph:
        rows.append({"pair": "emph missing", "pass": True, "warn": True,
                     "note": "add an emph token (green family, != link) for keyword emphasis"})
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("theme", help="preset name or a theme JSON file")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    rows = evaluate(load(args.theme))
    ok = all(r["pass"] for r in rows)
    if args.json:
        print(json.dumps({"passed": ok, "pairs": rows}, ensure_ascii=False, indent=2))
    else:
        for r in rows:
            if "ratio" not in r:
                print(f"{'WARN' if r['pass'] else 'FAIL'}  {r['pair']:<24} {r['note']}")
            else:
                print(f"{'PASS' if r['pass'] else 'FAIL'}  {r['pair']:<24} {r['ratio']:>5}:1 (>= {r['min']})")
        print("OVERALL:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
