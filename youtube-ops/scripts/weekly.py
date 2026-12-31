"""Compare the last two complete seven-day windows of one dated export."""
import argparse
import csv
import datetime as dt
import json
import re
from pathlib import Path


def summarize(source, end):
    reader = csv.reader(source, strict=True)
    if next(reader, None) != ["date", "views"]:
        raise ValueError("expected exactly date,views")
    daily = {}
    for row in reader:
        if len(row) != 2 or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", row[0]):
            raise ValueError(f"invalid row at line {reader.line_num}")
        day = dt.date.fromisoformat(row[0])
        if day in daily or not re.fullmatch(r"[0-9]+", row[1]):
            raise ValueError(f"duplicate day or invalid views at line {reader.line_num}")
        daily[day] = int(row[1])

    days = [end - dt.timedelta(days=i) for i in range(27, -1, -1)]
    if set(daily) != set(days):
        raise ValueError("expected exactly 28 consecutive dates through --end")

    def window(dates):
        return {"start": dates[0].isoformat(), "end": dates[-1].isoformat(),
                "views": sum(daily[d] for d in dates)}

    previous, latest = window(days[-14:-7]), window(days[-7:])
    baseline = previous["views"]
    delta = latest["views"] - baseline
    return {"period": window(days), "previous": previous, "latest": latest,
            "change": delta, "change_percent": round(delta * 100 / baseline, 2) if baseline else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--end", type=dt.date.fromisoformat, required=True)
    args = parser.parse_args()
    try:
        with args.csv.open("r", newline="", encoding="utf-8-sig") as source:
            print(json.dumps(summarize(source, args.end)))
    except (csv.Error, OSError, ValueError, OverflowError) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
