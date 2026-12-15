"""Audit normalized headphone-session CSVs; no network or HealthKit access."""
import argparse
import csv
import json
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

FIELDS = {"device", "start", "end"}


def audit(path, zone="UTC"):
    tz = ZoneInfo(zone)
    grouped = defaultdict(list)
    naive_sum = 0.0
    duplicates = 0
    seen = set()
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        rows = csv.DictReader(file)
        if not FIELDS.issubset(rows.fieldnames or []):
            raise ValueError("CSV requires device,start,end columns")
        for row in rows:
            try:
                device = row["device"].strip()
                start, end = (datetime.fromisoformat(row[k]) for k in ("start", "end"))
                if start.tzinfo is None or end.tzinfo is None:
                    raise ValueError("timestamps require UTC offsets")
                start, end = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
                if not device or end <= start:
                    raise ValueError("require a device and end > start")
            except (AttributeError, TypeError, ValueError) as error:
                raise ValueError(f"line {rows.line_num}: {error}") from error
            naive_sum += (end - start).total_seconds()
            sig = (device, start, end)
            if sig in seen:
                duplicates += 1
                continue
            seen.add(sig)
            grouped[device].append((start, end))
    totals = defaultdict(lambda: defaultdict(float))
    merged_seconds = 0.0
    gap_count = 0
    for device, spans in sorted(grouped.items()):
        union = []
        for start, end in sorted(spans):
            if union and start <= union[-1][1]:
                union[-1] = (union[-1][0], max(end, union[-1][1]))
            else:
                if union:
                    gap_count += 1
                union.append((start, end))
        for start, end in union:
            merged_seconds += (end - start).total_seconds()
            while start < end:
                day = start.astimezone(tz).date()
                next_midnight = datetime.combine(day + timedelta(days=1), datetime.min.time(), tzinfo=tz)
                stop = min(end, next_midnight.astimezone(timezone.utc))
                if stop <= start:
                    raise ValueError("unsupported civil date boundary for this time zone")
                totals[day.isoformat()][device] += (stop - start).total_seconds()
                start = stop
    return {"timezone": zone, "input_rows": len(seen) + duplicates,
            "exact_duplicate_rows": duplicates, "unobserved_gaps": gap_count,
            "raw_device_seconds": round(naive_sum, 6),
            "merged_device_seconds": round(merged_seconds, 6),
            "daily_device_seconds": {day: {d: round(s, 6) for d, s in per_device.items()}
                                     for day, per_device in totals.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", help="normalized device,start,end CSV")
    parser.add_argument("--zone", default="UTC", help="IANA time zone (default: UTC)")
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.csv, args.zone), sort_keys=True, indent=2))
    except (OSError, ValueError, ZoneInfoNotFoundError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()
