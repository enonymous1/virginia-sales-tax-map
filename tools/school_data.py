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
from pathlib import Path

from web_format import render_web_json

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
    "teaching_positions",
    "principals_positions",
    "avg_principal_salary",
    "assistant_principals_positions",
    "avg_assistant_principal_salary",
    "avg_teacher_aide_salary",
    "district_wide_instructional_positions",
    "avg_district_wide_salary",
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


# Table 19 extraction map (Superintendent's Annual Report, "Total
# Instructional Positions and Average Annual Salaries"; one row per
# division code in column A, header rows 5-6, footnotes below the
# data). Columns used, total positions / average annual salary:
#   teaching_positions / avg_teacher_salary ............ S / T
#   principals_positions / avg_principal_salary ........ G / H
#   assistant_principals_positions / avg_..._salary .... M / N
#   teacher_aides (count already in CSV) / avg_teacher_aide_salary
#                                                        W / X
#   district_wide_instructional_positions /
#     avg_district_wide_salary ......................... Y / Z
# Footnotes that shape the payroll panel: teaching positions include
# classroom teachers, guidance counselors, librarians, and technology
# instructors (so counselors/librarians have no separate Table 19
# salary — they are priced inside the teaching-positions average);
# teacher averages include supplemental salaries/wages but not
# employee bonuses; district-wide averages exclude supplements;
# joint divisions report under the fiscal agent only. Cross-checks
# on refresh: avg_teacher_salary, principals+assistant principals
# (G+M), and teacher aides (W) must match the counts already in the
# CSV; teachers_fte (Table 17b classroom teachers) is smaller than
# teaching_positions (S) by roughly the counselors/librarians count.
# doe.virginia.gov bot-blocks some hosts, so the file may need a
# manual download; never commit the downloaded XLSX.
TABLE19_COLUMNS = {
    "teaching_positions": "S",
    "avg_teacher_salary": "T",
    "principals_positions": "G",
    "avg_principal_salary": "H",
    "assistant_principals_positions": "M",
    "avg_assistant_principal_salary": "N",
    "teacher_aides": "W",
    "avg_teacher_aide_salary": "X",
    "district_wide_instructional_positions": "Y",
    "avg_district_wide_salary": "Z",
}

# Payroll-estimate wage tiers. Instructional roles use the
# division's own Table 19 average salary (in school_divisions.csv).
# Table 19 prices no support roles, so transportation/operations
# trades use the BLS OEWS Virginia statewide mean annual wage, May
# 2025 estimates (released May 15, 2026; verified 2026-12-10 against
# https://www.bls.gov/oes/2025/may/oessrcst.htm state table values).
# Those are statewide proxies, never division pay, and the trades
# groups include mechanics/maintenance staff priced at the
# driver/custodian proxy.
BLS_OEWS_VINTAGE = "May 2025"
BLS_OEWS_URL = "https://www.bls.gov/oes/2025/may/oessrcst.htm"
PAYROLL_ROLES = (
    # (label, positions field, tier, salary field (division tier) or
    #  BLS mean (statewide tier), source note)
    ("Teaching positions (teachers, counselors, librarians…)",
     "teaching_positions", "division", "avg_teacher_salary",
     "division average salary, VDOE Table 19; teaching positions "
     "include classroom teachers, guidance counselors, librarians, "
     "and technology instructors"),
    ("Principals", "principals_positions", "division",
     "avg_principal_salary",
     "division average salary, VDOE Table 19"),
    ("Assistant principals", "assistant_principals_positions",
     "division", "avg_assistant_principal_salary",
     "division average salary, VDOE Table 19"),
    ("Teacher aides", "teacher_aides", "division",
     "avg_teacher_aide_salary",
     "division average salary, VDOE Table 19"),
    ("District-wide instructional positions",
     "district_wide_instructional_positions", "division",
     "avg_district_wide_salary",
     "division average salary, VDOE Table 19; division-wide "
     "technology instructors and summer/adult-education instructors"),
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
        pay = division.get(wage) if tier == "division" else wage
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
        for _, field, tier, _, _ in PAYROLL_ROLES
        if tier == "division"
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
        "priced_share_pct": round(100 * priced / total, 2),
        "remainder": total - priced,
        "remainder_share_pct": round(100 * (total - priced) / total, 2),
        "teaching_share_of_instruction_pct": (
            round(100 * rows[0]["payroll"] / division["spend_instruction"], 2)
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
                    "salary_field": wage if tier == "division" else None,
                    "statewide_mean": (
                        wage if tier == "statewide" else None
                    ),
                    "note": note,
                }
                for label, field, tier, wage, note in PAYROLL_ROLES
            ],
        },
        "localities": dict(sorted(localities.items())),
    }
    return render_web_json(payload)
