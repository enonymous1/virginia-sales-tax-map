#!/usr/bin/env python3
"""Validate the rates dataset and its join to the boundary GeoJSON.

Checks (also covered by tests/test_data.py):
  * exactly 133 localities: 95 counties + 38 independent cities
  * no duplicate FIPS codes or slugs
  * tier counts 94 / 28 / 8 / 3 for 5.3 / 6.0 / 6.3 / 7.0 percent
  * components sum to the combined rate for every locality
  * rates.csv and the boundary GeoJSON join 1:1 on FIPS/GEOID
  * data/rates.json is in sync with data/rates.csv

Exit code 0 means every check passed.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_data import JSON_PATH, load_rows, render_json  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
GEOJSON_PATH = REPO_ROOT / "data" / "virginia-localities.geojson"

EXPECTED_TIERS = {5.3: 94, 6.0: 28, 6.3: 8, 7.0: 3}
EXPECTED_TYPES = {"county": 95, "city": 38}
COMPONENTS = ("state_rate", "local_rate", "regional_rate", "additional_local_rate")


def validate() -> list[str]:
    errors: list[str] = []
    rows = load_rows()

    if len(rows) != 133:
        errors.append(f"expected 133 localities, found {len(rows)}")
    types = Counter(row["locality_type"] for row in rows)
    if dict(types) != EXPECTED_TYPES:
        errors.append(f"locality type counts {dict(types)} != {EXPECTED_TYPES}")
    tiers = Counter(row["combined_rate"] for row in rows)
    if dict(tiers) != EXPECTED_TIERS:
        errors.append(f"tier counts {dict(tiers)} != {EXPECTED_TIERS}")

    for key in ("fips", "slug", "locality"):
        values = [row[key] for row in rows]
        duplicates = [v for v, count in Counter(values).items() if count > 1]
        if duplicates:
            errors.append(f"duplicate {key} values: {sorted(duplicates)}")

    for row in rows:
        component_sum = round(sum(row[field] for field in COMPONENTS), 4)
        if component_sum != row["combined_rate"]:
            errors.append(
                f"{row['locality']}: components sum to {component_sum}, "
                f"combined rate is {row['combined_rate']}"
            )
        if row["grocery_rate"] != 1.0:
            errors.append(f"{row['locality']}: grocery rate {row['grocery_rate']} != 1.0")
        if not row["fips"].startswith("51") or len(row["fips"]) != 5:
            errors.append(f"{row['locality']}: bad FIPS {row['fips']!r}")
        if row["locality_code"] != row["fips"][2:]:
            errors.append(f"{row['locality']}: locality_code != FIPS suffix")

    geojson = json.loads(GEOJSON_PATH.read_text(encoding="utf-8"))
    geo_fips = [f["properties"]["geoid"] for f in geojson["features"]]
    if sorted(geo_fips) != sorted(row["fips"] for row in rows):
        errors.append("boundary GeoJSON and rates.csv do not join 1:1 on FIPS/GEOID")
    if len(set(geo_fips)) != len(geo_fips):
        errors.append("boundary GeoJSON has duplicate GEOIDs")

    if not JSON_PATH.exists() or JSON_PATH.read_text(encoding="utf-8") != render_json(rows):
        errors.append("data/rates.json is stale; run python3 tools/build_data.py")

    return errors


def main() -> int:
    errors = validate()
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(
        "Data validation passed: 133 localities (95 counties, 38 cities), "
        "tiers 94/28/8/3, components sum, boundary join 1:1, rates.json in sync."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
