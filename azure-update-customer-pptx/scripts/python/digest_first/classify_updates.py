"""Classify Azure updates into Weekly / Appendix with customer rules supplied by a JSON config.

usage: python classify_updates.py --work <work_dir> --config <classify.config.json>
reads  <work>/updates_all.json   MRC-shaped items: id, title, created, status, products, tags, description, availabilities
       <work>/carryover.json     optional [{id, title, placement, priority, why, ret}] deferred from the previous delivery
writes <work>/classify.json      [{id, title, place, why, ret, priority, hidden}]

Config keys (customer values live only in the config, never in this script):
  appendixRules               [{"pattern": regex, "label": text}]  first match sends the item to Appendix
  retirementStaysAppendix     [label, ...]  retirement items matching these labels stay in Appendix
  priority1Pattern            regex  Weekly items matching it (and every retirement) are priority 1 (visible)
Priority 2 Weekly items and all Appendix items are hidden.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path


def is_retirement(item: dict) -> bool:
    title = (item.get("title") or "").strip()
    if title.startswith("Retirement"):
        return True
    if "Retirements" in (item.get("tags") or []):
        return True
    return any(a.get("ring") == "Retirement" for a in item.get("availabilities") or [])


def classify(updates: list[dict], config: dict, carryover: list[dict] | None = None) -> list[dict]:
    rules = [(re.compile(r["pattern"], re.I), r["label"]) for r in config.get("appendixRules", [])]
    keep_appendix = set(config.get("retirementStaysAppendix", []))
    p1_pattern = config.get("priority1Pattern")
    p1 = re.compile(p1_pattern, re.I) if p1_pattern else None

    rows = []
    for item in updates:
        title = (item.get("title") or "").strip()
        haystack = title + " | " + " ".join(item.get("products") or [])
        retirement = is_retirement(item)
        hit = next((label for rx, label in rules if rx.search(haystack)), None)
        place = "appendix" if hit else "weekly"
        # A retirement is the highest-value item, so it stays visible unless the matched label says the service is unused.
        if retirement and hit and hit not in keep_appendix:
            place = "weekly"
        priority = 1 if (retirement or (place == "weekly" and p1 and p1.search(haystack))) else 2
        rows.append(
            {
                "id": item["id"],
                "title": title,
                "place": place,
                "why": hit,
                "ret": retirement,
                "priority": priority,
                "hidden": place == "appendix" or priority == 2,
            }
        )

    # Deferred items are always listed, even outside the fetch period.
    have = {r["id"] for r in rows}
    for c in carryover or []:
        if c["id"] in have:
            continue
        rows.append(
            {
                "id": c["id"],
                "title": c.get("title", ""),
                "place": c.get("placement", "weekly"),
                "why": c.get("why"),
                "ret": c.get("ret", False),
                "priority": c.get("priority", 1),
                "hidden": False,
            }
        )
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", required=True)
    ap.add_argument("--config", required=True)
    args = ap.parse_args(argv)
    work = Path(args.work)
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    updates = json.loads((work / "updates_all.json").read_text(encoding="utf-8"))
    carry_path = work / "carryover.json"
    carryover = json.loads(carry_path.read_text(encoding="utf-8")) if carry_path.exists() else None
    rows = classify(updates, config, carryover)
    (work / "classify.json").write_text(json.dumps(rows, ensure_ascii=False, indent=0), encoding="utf-8")
    print(collections.Counter((r["place"], r["priority"]) for r in rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
