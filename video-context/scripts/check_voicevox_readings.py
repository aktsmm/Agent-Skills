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


def check(path, rules):
    if not isinstance(rules, dict) or not rules:
        raise ValueError("expected a nonempty object of phrase -> list of accepted readings")
    for phrase, forms in rules.items():
        if not phrase.strip() or not isinstance(forms, list) or not forms or not all(
            isinstance(f, str) and normalized(f) for f in forms
        ):
            raise ValueError(f"invalid phrase or readings: {phrase!r}")
    seen = set()
    flagged = 0
    hits = 0
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        item = json.loads(line)
        key = item["id"]
        if not isinstance(key, (str, int)) or not str(key).strip() or key in seen:
            raise ValueError(f"line {number}: missing or duplicate id")
        seen.add(key)
        text, kana = item["text"], item["kana"]
        if not isinstance(text, str) or not text.strip() or not isinstance(kana, str) or not normalized(kana):
            raise ValueError(f"line {number}: empty text or kana")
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
    if not seen:
        raise ValueError("no cues")
    print(f"cues={len(seen)} occurrences={hits} review={flagged}", file=sys.stderr)
    return 1 if flagged or not hits else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("queries", type=Path)
    parser.add_argument("rules", type=Path)
    args = parser.parse_args()
    try:
        result = check(args.queries, json.loads(args.rules.read_text(encoding="utf-8-sig")))
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.error(str(error))
    sys.exit(result)
