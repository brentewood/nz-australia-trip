#!/usr/bin/env python3
"""Create a blank journal folder for a new trip day."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python3 scripts/new_day.py YYYY-MM-DD", file=sys.stderr)
        return 1

    date = sys.argv[1]
    day_dir = ROOT / "journal" / date
    if day_dir.exists():
        print(f"{day_dir} already exists", file=sys.stderr)
        return 1

    (day_dir / "photos").mkdir(parents=True)
    (day_dir / "maps").mkdir()
    payload = {
        "date": date,
        "day_title": "",
        "entries": [
            {
                "id": f"{date}-01",
                "timestamp_local": f"{date}T09:00:00",
                "timezone": "Pacific/Auckland",
                "location_name": "",
                "note": "",
                "photos": [],
            }
        ],
    }
    (day_dir / "entries.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Created {day_dir}")
    print("Add photos to photos/, optional map snapshots to maps/, then edit entries.json.")
    print("Rebuild with: python3 scripts/build.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
