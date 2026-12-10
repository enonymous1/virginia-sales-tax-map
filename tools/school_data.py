#!/usr/bin/env python3
"""School-division context datasets: load, render JSON.

data/school_divisions.csv holds one row per operating Virginia school
division (FY2025): counters, per-pupil funding sources, and spending
by function from the VDOE Superintendent's Annual Report (Tables 1,
12, 13, 15, 17b, 18, 19), school counts from NCES CCD 2024-25, and
free/reduced-price meal eligibility from VDOE School Nutrition.
data/locality_schools.csv is the explicit crosswalk from the 133
county-equivalent localities to the division that serves them,
including the joint divisions. data/school_context.json is generated
from both by tools/build_data.py for the website.

Honesty rule: the education return is pooled in the division budget.
Nothing here attributes a specific sales-tax dollar to a specific
teacher, bus, or meal; the site's illustrative allocation spreads the
return in the division's actual spending proportions and says so.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DIVISIONS_CSV_PATH = REPO_ROOT / "data" / "school_divisions.csv"
CROSSWALK_CSV_PATH = REPO_ROOT / "data" / "locality_schools.csv"
SCHOOL_JSON_PATH = REPO_ROOT / "data" / "school_context.json"

SPEND_FIELDS = (
    "spend_administration",
    "spend_instruction",
    "spend_attendance_health",
    "spend_pupil_transportation",
    "spend_operations_maintenance",
    "spend_food_services",
    "spend_summer_school",
    "spend_adult_education",
    "spend_prekindergarten",
    "spend_other_programs",
    "spend_facilities",
    "spend_debt_service",
    "spend_contingency",
)
NUMERIC_FIELDS = (
    "adm",
    "membership_sep30",
    "schools",
    "teachers_fte",
    "principals_assistant_principals",
    "teacher_aides",
    "counselors_librarians",
    "total_instructional_positions",
    "support_positions",
    "transportation_trades_positions",
    "operations_trades_positions",
    "avg_teacher_salary",
    "sales_tax_receipts",
    "sales_tax_per_pupil",
    "local_per_pupil",
    "state_per_pupil",
    "federal_per_pupil",
    "total_operations_per_pupil",
    "total_operations",
    *SPEND_FIELDS,
    "total_disbursements",
    "free_reduced_eligible",
    "free_reduced_pct",
    "nutrition_membership",
)

# Localities whose division is shared or otherwise exceptional. The
# crosswalk must carry exactly these relationships; everything else is
# a locality's own division.
EXPECTED_RELATIONSHIPS = {
    "alleghany-county": "served-by",
    "covington-city": "served-by",
    "fairfax-county": "joint-fiscal-agent",
    "fairfax-city": "joint-partner",
    "greensville-county": "joint-fiscal-agent",
    "emporia-city": "joint-partner",
    "james-city-county": "joint-partner",
    "williamsburg-city": "joint-fiscal-agent",
}


def load_division_rows(csv_path: Path = DIVISIONS_CSV_PATH) -> list[dict]:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["division_code"] = int(row["division_code"])
        row["fiscal_year"] = int(row["fiscal_year"])
        for field in NUMERIC_FIELDS:
            row[field] = float(row[field]) if row[field] else None
    rows.sort(key=lambda r: r["division_code"])
    return rows


def load_crosswalk_rows(csv_path: Path = CROSSWALK_CSV_PATH) -> list[dict]:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["division_code"] = int(row["division_code"])
    rows.sort(key=lambda r: r["locality"])
    return rows


def render_school_json(divisions: list[dict], crosswalk: list[dict]) -> str:
    by_code = {row["division_code"]: row for row in divisions}
    localities = {}
    for entry in crosswalk:
        division = by_code[entry["division_code"]]
        localities[entry["slug"]] = {
            "locality": entry["locality"],
            "relationship": entry["relationship"],
            "note": entry["note"],
            "division": division,
        }
    payload = {
        "description": (
            "School-division context for each Virginia locality, FY2025: "
            "counters, per-pupil funding sources, and spending by "
            "function. Generated from data/school_divisions.csv and "
            "data/locality_schools.csv by tools/build_data.py; do not edit. "
            "Joint divisions are shared by both localities; do not sum "
            "division rows across localities."
        ),
        "source": (
            "Virginia Department of Education Superintendent's Annual "
            "Report FY2025 (Tables 1, 12, 13, 15, 17b, 18, 19); NCES "
            "Common Core of Data 2024-25 school directory; VDOE School "
            "Nutrition free/reduced-price eligibility, Oct 31 2024"
        ),
        "source_url": (
            "https://www.doe.virginia.gov/data-policy-funding/data-reports/"
            "statistics-reports/superintendent-s-annual-report"
        ),
        "fiscal_year": divisions[0]["fiscal_year"],
        "localities": dict(sorted(localities.items())),
    }
    return json.dumps(payload, indent=2) + "\n"
