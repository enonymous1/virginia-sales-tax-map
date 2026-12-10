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


# Payroll-estimate wage tiers. Teachers use the division's own average
# salary (VDOE Table 19, in school_divisions.csv). Other roles have no
# division salary in the dataset (full Table 19 was not extracted and
# doe.virginia.gov blocks this build host), so they are priced at the
# BLS OEWS Virginia statewide mean annual wage, May 2025 estimates
# (released May 15, 2026; verified 2026-12-10 against
# https://www.bls.gov/oes/2025/may/oessrcst.htm state table values).
# These are statewide proxies, never division pay. Counselors &
# librarians are one combined VDOE count, priced at the simple average
# of the two BLS means. Transportation/operations trades include
# mechanics/maintenance staff priced at the driver/custodian proxy.
BLS_OEWS_VINTAGE = "May 2025"
BLS_OEWS_URL = "https://www.bls.gov/oes/2025/may/oessrcst.htm"
PAYROLL_ROLES = (
    # (label, positions field, tier, BLS mean or None, SOC/proxy note)
    ("Teachers", "teachers_fte", "division", None,
     "division average salary, VDOE Table 19"),
    ("Teacher aides", "teacher_aides", "statewide", 40960,
     "BLS Teaching Assistants, Except Postsecondary (25-9045)"),
    ("Principals & assistant principals",
     "principals_assistant_principals", "statewide", 115800,
     "BLS Education Administrators, Kindergarten through Secondary "
     "(11-9032)"),
    ("Counselors & librarians", "counselors_librarians", "statewide",
     74580,
     "average of BLS Educational/Guidance Counselors (21-1012, "
     "$71,920) and Librarians (25-4022, $77,240); VDOE reports one "
     "combined count"),
    ("Transportation trades (drivers, mechanics…)",
     "transportation_trades_positions", "statewide", 53390,
     "BLS Bus Drivers, School (53-3051) proxy for the whole group"),
    ("Operations & maintenance trades", "operations_trades_positions",
     "statewide", 36490,
     "BLS Janitors and Cleaners (37-2011) proxy for the whole group"),
)


def estimate_payroll(division: dict) -> dict | None:
    """Estimated base-pay payroll by role for one division.

    Returns None when staffing/disbursement data is unavailable
    (Northumberland). Priced rows are positions x average pay; the
    remainder against total disbursements is benefits, unpriced
    roles, non-personnel spending, capital, and debt — it is shown,
    never allocated.
    """
    if not division.get("total_disbursements") or not division.get(
        "teachers_fte"
    ):
        return None
    rows = []
    for label, field, tier, wage, note in PAYROLL_ROLES:
        positions = division.get(field)
        if not positions:
            continue
        pay = division["avg_teacher_salary"] if tier == "division" else wage
        if not pay:
            continue
        rows.append({
            "label": label,
            "positions": positions,
            "avg_pay": pay,
            "tier": tier,
            "note": note,
            "payroll": positions * pay,
        })
    priced = sum(row["payroll"] for row in rows)
    total = division["total_disbursements"]
    instructional_priced = sum(
        division.get(field) or 0
        for _, field, _, _, _ in PAYROLL_ROLES[:4]
    )
    other_instructional = (
        (division.get("total_instructional_positions") or 0)
        - instructional_priced
    )
    other_support = (
        (division.get("support_positions") or 0)
        - (division.get("transportation_trades_positions") or 0)
        - (division.get("operations_trades_positions") or 0)
    )
    return {
        "rows": rows,
        "priced_payroll": priced,
        "priced_share_pct": 100 * priced / total,
        "remainder": total - priced,
        "remainder_share_pct": 100 * (total - priced) / total,
        "teacher_share_of_instruction_pct": (
            100 * rows[0]["payroll"] / division["spend_instruction"]
            if rows and division.get("spend_instruction") else None
        ),
        "unpriced_positions": {
            "other_instructional": max(other_instructional, 0),
            "other_support": max(other_support, 0),
        },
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
        "payroll_wages": {
            "bls_oews_vintage": BLS_OEWS_VINTAGE,
            "bls_oews_url": BLS_OEWS_URL,
            "roles": [
                {
                    "label": label,
                    "field": field,
                    "tier": tier,
                    "statewide_mean": wage,
                    "note": note,
                }
                for label, field, tier, wage, note in PAYROLL_ROLES
            ],
        },
        "localities": dict(sorted(localities.items())),
    }
    return json.dumps(payload, indent=2) + "\n"
