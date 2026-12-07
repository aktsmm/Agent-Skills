#!/usr/bin/env python3
"""check_theme_contrast.py - contrast check for a theme token set (step 0).

Run it on every palette before the user sees it: a fixed preset, a palette
derived from a free-text description, or one mapped from the user's template.

Rules (references/themes.md):
  text, muted, accent, accent2, link  vs bg and vs surface  >= 4.5:1
  chart colours vs surface (bars, lines)                     >= 3.0:1

Usage:
    python check_theme_contrast.py light-clean
    python check_theme_contrast.py theme.json     # explicit keys, or {"preset": ..., overrides}
    python check_theme_contrast.py theme.json --json
Exit code 0 = every pair passes, 1 = at least one pair fails.
"""
import argparse
import json
import sys
from pathlib import Path

from deck_theme import PRESETS, contrast, resolve_theme

TEXT_KEYS = ("text", "muted", "accent", "accent2", "link")
TEXT_MIN, CHART_MIN = 4.5, 3.0


def load(arg):
    if arg in PRESETS:
        return resolve_theme({"preset": arg})
    return resolve_theme(json.loads(Path(arg).read_text(encoding="utf-8")))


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
            print(f"{'PASS' if r['pass'] else 'FAIL'}  {r['pair']:<24} {r['ratio']:>5}:1 (>= {r['min']})")
        print("OVERALL:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
