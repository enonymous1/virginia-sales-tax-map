#!/usr/bin/env python3
"""Generate data/rates.json from the canonical data/rates.csv.

rates.csv is the hand-edited source of truth (see docs/updating-rates.md).
rates.json is generated for the website and must never be edited by hand;
CI fails if the two drift apart.

Usage:
    python3 tools/build_data.py           # rewrite data/rates.json
    python3 tools/build_data.py --check   # fail if rates.json is stale
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = REPO_ROOT / "data" / "rates.csv"
JSON_PATH = REPO_ROOT / "data" / "rates.json"

RATE_FIELDS = (
    "combined_rate",
    "state_rate",
    "local_rate",
    "regional_rate",
    "additional_local_rate",
    "grocery_rate",
)


def load_rows(csv_path: Path = CSV_PATH) -> list[dict]:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        for field in RATE_FIELDS:
            row[field] = float(row[field])
    rows.sort(key=lambda r: r["locality"])
    return rows


def render_json(rows: list[dict]) -> str:
    payload = {
        "description": (
            "Virginia general retail sales and use tax rates by locality. "
            "Generated from data/rates.csv by tools/build_data.py; do not edit."
        ),
        "source": "Virginia Department of Taxation (Virginia Tax)",
        "source_url": "https://www.tax.virginia.gov/retail-sales-and-use-tax",
        "checked_at": max(row["checked_at"] for row in rows),
        "localities": rows,
    }
    return json.dumps(payload, indent=2) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if rates.json is stale")
    args = parser.parse_args(argv)

    rendered = render_json(load_rows())
    if args.check:
        current = JSON_PATH.read_text(encoding="utf-8") if JSON_PATH.exists() else ""
        if current != rendered:
            print(
                "data/rates.json is stale; run: python3 tools/build_data.py",
                file=sys.stderr,
            )
            return 1
        print("data/rates.json is in sync with data/rates.csv")
        return 0
    JSON_PATH.write_text(rendered, encoding="utf-8")
    print(f"Wrote {JSON_PATH} ({len(rendered):,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
