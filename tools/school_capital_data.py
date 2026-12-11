#!/usr/bin/env python3
"""School capital + debt and additional-tax profiles: load, render.

data/school_capital.csv holds one row per locality (FY2025) joining
two views of school capital money that must never be added together:

* APA (locality books): education capital projects and education
  debt service from the Auditor of Public Accounts FY2025 amended
  Comparative Report (report 24854), the same figures carried in
  data/local_government.csv (capital_education / debt_education).
  123 of 133 localities reported; the 10 not-reported localities
  stay blank, never zero-filled. Statewide: $2,221,206,264 capital
  + $1,430,842,743 debt service.
* VDOE (division books): facilities spending and division-paid debt
  service from the Superintendent's Annual Report FY2025 (the
  spend_facilities / spend_debt_service columns of
  data/school_divisions.csv), joined through the locality/division
  crosswalk. 130 of 131 divisions reported (Northumberland County
  did not submit); statewide $1,918,932,182.31 facilities +
  $748,947,702.47 division-paid debt. 46 divisions report zero
  debt service because the locality, not the division, pays the
  school debt directly -- that debt is excluded from the division
  books, not absent.

The two views overlap (a locality-funded project can appear as APA
capital and as VDOE facilities; debt sits on whichever books pay
it), so APA and VDOE figures are shown side by side, separately
labeled, and never summed. Capital spending is lumpy: a single
year is a snapshot of where each locality sits in its building
cycle, not a steady-state effort measure. The headline per-pupil
figure is APA capital + debt over division ADM, shown only where
the locality has its own division; for shared divisions the ADM
denominator covers both localities, so no per-pupil figure is
shown rather than a misleading one.

Eight localities also levy the additional 1% local sales tax for
school construction/renovation (Va. Code section 58.1-605.1,
referendum-approved, restricted to capital projects including bond
financing costs; not levied on groceries or essential hygiene
products). Their profile fields record the referendum, effective
date, expiry (ballot question, or Charlotte County's ordinance as
amended), projects, and cumulative collections through FY2025:
$119,686,128 across the eight, from Virginia Tax records obtained
by the Virginia Mercury (Mecklenburg County was authorized but
never levied). Exact FY2025 collections by locality are not
published as open data -- the state figures came from a records
request -- so fy2025_collections is blank except Pittsylvania
County, whose county financial dashboard reports $3,739,965.71.
Cumulative-minus-prior-year residuals are never presented as a
year's collections. The Historic Triangle 1% (James City,
Williamsburg, York) is a different tax and carries no profile.
"""

from __future__ import annotations

import csv
from pathlib import Path

from web_format import render_web_json

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHOOL_CAPITAL_CSV_PATH = REPO_ROOT / "data" / "school_capital.csv"
SCHOOL_CAPITAL_JSON_PATH = REPO_ROOT / "data" / "school_capital.json"

FISCAL_YEAR = 2025
RETRIEVED_AT = "2026-12-11"
APA_URL = (
    "https://www.apa.virginia.gov/local-government/reports/"
    "comparative-reports/24854"
)
VDOE_URL = (
    "https://www.doe.virginia.gov/data-policy-funding/data-reports/"
    "statistics-reports/superintendent-s-annual-report"
)
CUMULATIVE_SOURCE_URL = (
    "https://allvirginia.news/news/virginia-localities-weigh-1-sales-"
    "tax-for-school-construction-as-voters-decide-o"
)
CODE_URL = "https://law.lis.virginia.gov/vacode/title58.1/chapter6/section58.1-605.1/"

# Guard-tested universe accounting (validator + tests).
APA_REPORTED_LOCALITIES = 123
APA_NOT_REPORTED_LOCALITIES = 10
APA_EDUCATION_CAPITAL_TOTAL = 2_221_206_264
APA_EDUCATION_DEBT_TOTAL = 1_430_842_743
VDOE_REPORTED_DIVISIONS = 130
VDOE_DIVISIONS = 131
VDOE_FACILITIES_TOTAL = 1_918_932_182.31
VDOE_DEBT_TOTAL = 748_947_702.47
VDOE_ZERO_DEBT_DIVISIONS = 46
ADDITIONAL_LOCALITIES = (
    "charlotte-county",
    "danville-city",
    "gloucester-county",
    "halifax-county",
    "henry-county",
    "northampton-county",
    "patrick-county",
    "pittsylvania-county",
)
ADDITIONAL_CUMULATIVE_TOTAL = 119_686_128
PITTSYLVANIA_FY2025_COLLECTIONS = 3_739_965.71

NUMERIC_FIELDS = (
    "apa_education_capital",
    "apa_education_debt_service",
    "adm",
    "vdoe_facilities",
    "vdoe_debt_service",
    "additional_rate",
    "cumulative_through_fy2025",
    "fy2025_collections",
)


def apa_total(row: dict) -> float | None:
    """APA education capital + debt; None where not reported."""
    if row["apa_education_capital"] is None:
        return None
    return row["apa_education_capital"] + row["apa_education_debt_service"]


def apa_per_pupil(row: dict) -> float | None:
    """Headline APA capital+debt per pupil (own division only).

    Shared divisions' ADM covers both localities, so a per-pupil
    figure from one locality's APA dollars would mislead; those
    rows return None and the dialog says why.
    """
    total = apa_total(row)
    if total is None or row["relationship"] != "own" or not row["adm"]:
        return None
    return round(total / row["adm"], 2)


def load_school_capital_rows(
    csv_path: Path = SCHOOL_CAPITAL_CSV_PATH,
) -> list[dict]:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["fiscal_year"] = int(row["fiscal_year"])
        row["division_code"] = int(row["division_code"])
        row["first_collection_fy"] = (
            int(row["first_collection_fy"])
            if row["first_collection_fy"] else None
        )
        for field in NUMERIC_FIELDS:
            row[field] = float(row[field]) if row[field] else None
    rows.sort(key=lambda r: r["locality"])
    return rows


def _web_row(row: dict) -> dict:
    # The CSV keeps full provenance per row; the website JSON carries
    # the figures and profile text, with sources at payload level
    # (per-row referendum/cumulative URLs stay: they differ by row).
    return {
        "slug": row["slug"],
        "locality": row["locality"],
        "fiscal_year": row["fiscal_year"],
        "apa_status": row["apa_status"],
        "apa_education_capital": row["apa_education_capital"],
        "apa_education_debt_service": row["apa_education_debt_service"],
        "apa_total": apa_total(row),
        "apa_per_pupil": apa_per_pupil(row),
        "division_name": row["division_name"],
        "relationship": row["relationship"],
        "adm": row["adm"],
        "vdoe_facilities": row["vdoe_facilities"],
        "vdoe_debt_service": row["vdoe_debt_service"],
        "additional_rate": row["additional_rate"],
        "additional_effective": row["additional_effective"] or None,
        "referendum_date": row["referendum_date"] or None,
        "referendum_expiry": row["referendum_expiry"] or None,
        "expiry_basis": row["expiry_basis"] or None,
        "cumulative_through_fy2025": row["cumulative_through_fy2025"],
        "first_collection_fy": row["first_collection_fy"],
        "fy2025_collections": row["fy2025_collections"],
        "fy2025_collections_source": (
            row["fy2025_collections_source"] or None
        ),
        "projects": row["projects"] or None,
        "notes": row["notes"] or None,
        "referendum_source_url": row["referendum_source_url"] or None,
    }


def render_school_capital_json(rows: list[dict]) -> str:
    payload = {
        "description": (
            "School capital + debt FY2025 by locality, two views "
            "never summed: APA locality books (education capital "
            "$2,221,206,264 + education debt service "
            "$1,430,842,743 across 123 reporting localities; 10 not "
            "reported, blank never zero) and VDOE division books "
            "(facilities $1,918,932,182.31 + division-paid debt "
            "service $748,947,702.47 across 130 of 131 divisions; "
            "46 divisions report zero debt because the locality "
            "pays it directly). Plus additional 1% school-tax "
            "profiles for the eight levying localities: cumulative "
            "collections through FY2025 total $119,686,128; exact "
            "FY2025 collections are not open data except "
            "Pittsylvania County ($3,739,965.71, county dashboard). "
            "Generated from data/school_capital.csv by "
            "tools/build_data.py; do not edit. Capital spending is "
            "lumpy -- one year is a snapshot, not steady effort."
        ),
        "fiscal_year": FISCAL_YEAR,
        "retrieved_at": RETRIEVED_AT,
        "apa_url": APA_URL,
        "vdoe_url": VDOE_URL,
        "cumulative_source_url": CUMULATIVE_SOURCE_URL,
        "code_url": CODE_URL,
        "statewide": {
            "apa_reported_localities": APA_REPORTED_LOCALITIES,
            "apa_not_reported_localities": APA_NOT_REPORTED_LOCALITIES,
            "apa_education_capital": APA_EDUCATION_CAPITAL_TOTAL,
            "apa_education_debt_service": APA_EDUCATION_DEBT_TOTAL,
            "vdoe_reported_divisions": VDOE_REPORTED_DIVISIONS,
            "vdoe_divisions": VDOE_DIVISIONS,
            "vdoe_facilities": VDOE_FACILITIES_TOTAL,
            "vdoe_debt_service": VDOE_DEBT_TOTAL,
            "vdoe_zero_debt_divisions": VDOE_ZERO_DEBT_DIVISIONS,
            "additional_localities": len(ADDITIONAL_LOCALITIES),
            "additional_cumulative_through_fy2025": (
                ADDITIONAL_CUMULATIVE_TOTAL
            ),
        },
        "localities": {row["slug"]: _web_row(row) for row in rows},
    }
    return render_web_json(payload)
