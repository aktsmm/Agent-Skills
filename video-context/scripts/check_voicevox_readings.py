"""Offline VOICEVOX reading preflight. Reads JSONL, never sends or rewrites text."""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path


def normalized(value):
    value = unicodedata.normalize("NFKC", value)
    value = "".join(chr(ord(c) + 96) if "ぁ" <= c <= "ゖ" else c for c in value)
    return re.sub(r"[^ァ-ヺー]", "", value)


def inventory(path, fields):
    rows = []
    seen = set()
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        row = json.loads(line)
        key = row["id"]
        if type(key) not in (str, int) or not str(key).strip() or key in seen:
            raise ValueError(f"line {number}: missing or duplicate id")
        seen.add(key)
        if any(not isinstance(row[f], str) or not row[f].strip() for f in fields):
            raise ValueError(f"line {number}: empty field")
        if "kana" in fields and not normalized(row["kana"]):
            raise ValueError(f"line {number}: empty kana")
        rows.append((key, *(row[f] for f in fields)))
    if not rows:
        raise ValueError("no cues")
    return rows


def check(path, rules, script=None, reviewed=None):
    if not isinstance(rules, dict) or not rules:
        raise ValueError("expected a nonempty object of phrase -> list of accepted readings")
    for phrase, forms in rules.items():
        if not phrase.strip() or not isinstance(forms, list) or not forms or not all(
            isinstance(f, str) and normalized(f) for f in forms
        ):
            raise ValueError(f"invalid phrase or readings: {phrase!r}")
    rows = inventory(path, ("text", "kana"))
    flagged = hits = 0
    for name, source, fields in (("script", script, ("text",)), ("reviewed", reviewed, ("text", "kana"))):
        if source is None:
            continue
        expected = inventory(source, fields)
        for i in range(max(len(rows), len(expected))):
            if i >= len(rows) or i >= len(expected) or rows[i][:1+len(fields)] != expected[i]:
                print(f"REVIEW {name} line {i+1}", file=sys.stderr)
                flagged += 1
    for key, text, kana in rows:
        actual = normalized(kana)
        for phrase, forms in rules.items():
            count = text.count(phrase)
            if not count:
                continue
            hits += count
            alternatives = sorted(set(map(normalized, forms)), key=len, reverse=True)
            found = len(re.findall("|".join(map(re.escape, alternatives)), actual))
            status = "REVIEW" if found != count else "MATCH"
            flagged += int(status == "REVIEW")
            print(json.dumps(dict(id=key, phrase=phrase, expected=count, found=found,
                                  status=status, kana=actual), ensure_ascii=False))
    print(f"cues={len(rows)} occurrences={hits} review={flagged}", file=sys.stderr)
    return 1 if flagged or not hits else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("queries", type=Path)
    parser.add_argument("rules", type=Path)
    parser.add_argument("--script", type=Path, help="Ordered source JSONL with id and text")
    parser.add_argument("--reviewed", type=Path, help="Reviewed JSONL with id, text and raw kana")
    args = parser.parse_args()
    try:
        result = check(args.queries, json.loads(args.rules.read_text(encoding="utf-8-sig")),
                       args.script, args.reviewed)
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.error(str(error))
    sys.exit(result)
