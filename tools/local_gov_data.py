#!/usr/bin/env python3
"""Local-government context dataset: load, render JSON.

data/local_government.csv holds one row per county-equivalent
locality (all 133) from the Virginia Auditor of Public Accounts
(APA) Comparative Report of Local Government Revenues and
Expenditures, FY2025 amended report (October 5, 2026; original
April 26, 2026): general-government revenue by source (Exhibits
A/B/B-2), maintenance-and-operation spending by function
(Exhibit C), capital projects (Exhibit D total applications), and
debt service (Exhibit E total applications). data/local_government
.json is generated from it by tools/build_data.py for the website.

Ten localities had not submitted FY2025 transmittal data as of the
amended report; their rows carry status "not-reported" and blank
figures. They are shown as unavailable, never estimated.

Honesty rules: the local-option 1% is pooled in the locality's
general fund, so the site's illustrative allocation spreads it in
the locality's actual spending proportions and says so. The
education function here is the school division's operating
spending as reported through the locality (Exhibit C-6) — the same
dollars the school layer breaks down by division function — so the
two layers must not be added together, and neither is the state
1% education return.
"""

from __future__ import annotations

import csv
from pathlib import Path

from web_format import render_web_json

REPO_ROOT = Path(__file__).resolve().parent.parent
LOCAL_GOV_CSV_PATH = REPO_ROOT / "data" / "local_government.csv"
LOCAL_GOV_JSON_PATH = REPO_ROOT / "data" / "local_government.json"

SOURCE_URL = (
    "https://www.apa.virginia.gov/local-government/reports/"
    "comparative-reports/24854"
)

# Maintenance-and-operation functions (Exhibit C), in exhibit order.
MO_FIELDS = (
    "spend_general_admin",
    "spend_judicial",
    "spend_public_safety",
    "spend_public_works",
    "spend_health_human_services",
    "spend_education",
    "spend_parks_recreation_culture",
    "spend_community_development",
    "spend_nondepartmental",
)
# Full spending mix: M&O functions + capital projects (Exhibit D
# total applications) + debt service (Exhibit E total applications).
LOCAL_GOV_SPEND_FIELDS = (*MO_FIELDS, "spend_capital_projects", "spend_debt_service")
REVENUE_FIELDS = (
    "revenue_local",
    "revenue_commonwealth",
    "revenue_federal_passthrough",
    "revenue_direct_federal",
)
NUMERIC_FIELDS = (
    "population",
    *REVENUE_FIELDS,
    "revenue_total",
    "local_property_taxes",
    "local_other_taxes",
    "local_sales_use_taxes",
    "local_charges_for_services",
    *MO_FIELDS,
    "spend_maintenance_operations",
    "spend_capital_projects",
    "capital_education",
    "spend_debt_service",
    "debt_education",
    "spend_total",
)

# Localities with no FY2025 data in the amended report (transmittal
# data not submitted as of October 5, 2026). Exactly these rows may
# carry status "not-reported"; anything else is a data bug.
EXPECTED_NOT_REPORTED = {
    "amherst-county",
    "caroline-county",
    "colonial-heights-city",
    "emporia-city",
    "franklin-city",
    "halifax-county",
    "hopewell-city",
    "king-william-county",
    "manassas-park-city",
    "warren-county",
}


def load_local_gov_rows(csv_path: Path = LOCAL_GOV_CSV_PATH) -> list[dict]:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["fiscal_year"] = int(row["fiscal_year"])
        for field in NUMERIC_FIELDS:
            row[field] = float(row[field]) if row[field] else None
    rows.sort(key=lambda r: r["locality"])
    return rows


def render_local_gov_json(rows: list[dict]) -> str:
    payload = {
        "description": (
            "Local-government revenue and spending context for each "
            "Virginia locality, FY2025: revenue by source, "
            "maintenance-and-operation spending by function, capital "
            "projects, and debt service. Generated from "
            "data/local_government.csv by tools/build_data.py; do not "
            "edit. Localities with status not-reported had not "
            "submitted FY2025 data to the APA as of the amended "
            "report; their figures are unavailable, not estimated. "
            "The education function overlaps the school layer (same "
            "division operating dollars); do not add the layers."
        ),
        "source": (
            "Virginia Auditor of Public Accounts, Comparative Report "
            "of Local Government Revenues and Expenditures, FY2025 "
            "amended report (October 5, 2026), Exhibits A, B, B-2, "
            "C, D, E"
        ),
        "source_url": SOURCE_URL,
        "fiscal_year": rows[0]["fiscal_year"],
        "localities": {row["slug"]: row for row in sorted(rows, key=lambda r: r["slug"])},
    }
    return render_web_json(payload)
