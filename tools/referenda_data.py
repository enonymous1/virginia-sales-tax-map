#!/usr/bin/env python3
"""Nov 2026 additional-tax referendum tracker: load, render JSON.

data/referenda_2026.csv holds the 47 localities that voted Nov 3,
2026 on an additional local sales tax of up to 1% (Va. Code
58.1-605.1; 32 counties, 15 cities) plus Washington County's
scheduled Apr 6, 2027 special-election referendum. Certified
results: 15 passed, 32 failed (Virginia Department of Elections
official export created Dec 7, 2026). 46 questions were school
capital only; Fairfax City (Planning District 8) may use revenue
for school capital, public transportation, or both.

Honesty rules:
* Authorized is not adopted is not collecting. A passed
  referendum only authorizes an ordinance; as of Dec 11, 2026 no
  new rate is effective or collecting anywhere, and Virginia Tax
  has published no 2027 effective dates for these localities.
  The choropleth keeps showing current rates.
* Ordinance status is as found on Dec 11, 2026: 5 adopted
  (Waynesboro Nov 23; Fairfax City, Winchester, Prince Edward
  Dec 8; Albemarle Dec 9), 5 pending (Charlottesville and
  Martinsville advanced; hearings Radford Dec 14, Chesterfield
  Dec 16, Rappahannock Jan 4), 5 unknown (no ordinance action
  found -- not proof none happened).
* Effective-date law conflicts: 58.1-605.1 says the ordinance is
  effective the first day of a month at least 120 days after
  adoption, while 58.1-605 says any local rate change is
  effective only on the first day of a calendar quarter (with
  30 days' notice to remote sellers). May 1, 2027 claims
  (Albemarle, Prince Edward) satisfy the first rule, not the
  second; Winchester's Apr 8 claim satisfies neither as written;
  Jul 1, 2027 (Fairfax City) satisfies both. Waynesboro (adopted
  Nov 23) could plausibly start Apr 1, 2027. All claims stay
  labeled unresolved until Virginia Tax publishes dates.
"""

from __future__ import annotations

import csv
from pathlib import Path

from web_format import render_web_json

REPO_ROOT = Path(__file__).resolve().parent.parent
REFERENDA_CSV_PATH = REPO_ROOT / "data" / "referenda_2026.csv"
REFERENDA_JSON_PATH = REPO_ROOT / "data" / "referenda_2026.json"

AS_OF = "2026-12-11"
ELECTION_DATE = "2026-11-03"
CERTIFIED_AT = "2026-12-07"
# Guard-tested universe accounting (validator + tests).
VOTED = 47
VOTED_COUNTIES = 32
VOTED_CITIES = 15
PASSED = 15
FAILED = 32
SCHEDULED = 1  # Washington County, Apr 6, 2027
ORDINANCE_COUNTS = {
    "adopted": 5,
    "advanced": 2,
    "hearing_scheduled": 3,
    "unknown": 5,
    "not_applicable": 32,
    "scheduled_election": 1,
}
# Map-layer status per row: adopted / pending / unknown / failed /
# scheduled; localities with no row are "none" (85 of 133).
MAP_STATUS_COUNTS = {
    "adopted": 5,
    "pending": 5,
    "unknown": 5,
    "failed": 32,
    "scheduled": 1,
    "none": 85,
}
ELECT_EXPORT_URL = (
    "https://enr.elections.virginia.gov/cdn/results/virginia/"
    "export-2026-November-General.json"
)
ELECT_RESULTS_URL = (
    "https://enr.elections.virginia.gov/results/public/virginia/"
    "elections/2026-November-General"
)


def map_status(row: dict) -> str:
    if row["result"] == "failed":
        return "failed"
    if row["result"] == "scheduled":
        return "scheduled"
    if row["ordinance_status"] == "adopted":
        return "adopted"
    if row["ordinance_status"] in ("advanced", "hearing_scheduled"):
        return "pending"
    return "unknown"


def load_referenda_rows() -> list[dict]:
    with REFERENDA_CSV_PATH.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        for field in ("yes_votes", "no_votes"):
            row[field] = int(row[field]) if row[field] else None
        row["yes_percent"] = (
            float(row["yes_percent"]) if row["yes_percent"] else None
        )
        row["map_status"] = map_status(row)
    return rows


def render_referenda_json(rows: list[dict]) -> str:
    payload = {
        "description": (
            "Additional local sales tax (up to 1%, Va. Code "
            "58.1-605.1) referenda tracker as of Dec 11, 2026: "
            "47 localities voted Nov 3, 2026 (32 counties, 15 "
            "cities), 15 passed and 32 failed in certified "
            "results (ELECT official export, Dec 7, 2026); "
            "Washington County votes Apr 6, 2027. Authorized is "
            "not adopted is not collecting: 5 ordinances adopted, "
            "5 pending, 5 unknown, and no new rate is effective "
            "or collecting yet -- Virginia Tax has published no "
            "2027 dates, and the 120-day/first-of-month rule "
            "conflicts with the calendar-quarter rule, so claimed "
            "start dates are unresolved. Generated from "
            "data/referenda_2026.csv by tools/build_data.py; "
            "do not edit."
        ),
        "as_of": AS_OF,
        "election_date": ELECTION_DATE,
        "certified_at": CERTIFIED_AT,
        "counts": {
            "voted": VOTED,
            "passed": PASSED,
            "failed": FAILED,
            "scheduled": SCHEDULED,
            **{f"map_{k}": v for k, v in MAP_STATUS_COUNTS.items()},
        },
        "localities": rows,
    }
    return render_web_json(payload)
