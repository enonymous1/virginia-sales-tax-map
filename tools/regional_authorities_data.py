#!/usr/bin/env python3
"""Regional authorities layer: load, render JSON.

data/regional_authorities.csv holds the four FY2025 regional
recipients of the 0.7% regional transportation tax (HRTAC 14
localities, NVTA 9, CVTA 8 map localities + Town of Ashland) and
the 1.0% Historic Triangle tax (3 localities, also HRTAC members
-- 31 distinct map localities in all). Members and top projects
live in data/regional_authority_members.csv /
data/regional_authority_projects.csv.

Honesty rules:
* SYIP do-not-add: authority money is one pooled funding source
  inside the VDOT SYIP programmed allocations shown in the same
  dialog; the two must never be added together.
* Sales-tax headline is Virginia Tax net collections
  (data/fiscal_history.csv); authority-reported sales tax differs
  slightly (timing/refunds/basis) and is carried separately --
  the split bar uses authority total revenue, so its sales slice
  is the authority figure (CVTA/HT: see row notes).
* Distributions are shown per locality only where sourced
  (NVTA RD856 Table 4). CVTA per-locality distributions are not
  in its FY2025 audit and the Historic Triangle locality half
  has no published per-locality split in RD963; both stay blank,
  never estimated or residual-derived.
* CVTA audited figures are rounded (about $244.3M revenue,
  $185.2M expenses); unspent regional funds carry forward, so
  the 35/50/15 split does not match one year's spending shares.
* HRTAC project spending is debt-financed: FY2025 project
  expenditures ($499.7M) exceed one year's collections by
  design, serviced from pooled taxes/tolls over years.
* NoVA Gateway project counts/statuses are manually maintained
  dashboard entries (about 406), not audited figures.
"""

from __future__ import annotations

import csv
from pathlib import Path

from web_format import render_web_json

REPO_ROOT = Path(__file__).resolve().parent.parent
AUTHORITIES_CSV_PATH = REPO_ROOT / "data" / "regional_authorities.csv"
MEMBERS_CSV_PATH = REPO_ROOT / "data" / "regional_authority_members.csv"
PROJECTS_CSV_PATH = REPO_ROOT / "data" / "regional_authority_projects.csv"
AUTHORITIES_JSON_PATH = REPO_ROOT / "data" / "regional_authorities.json"

FISCAL_YEAR = 2025
RETRIEVED_AT = "2026-12-11"
# Guard-tested universe accounting (validator + tests).
AUTHORITY_IDS = ("hrtac", "nvta", "cvta", "historic-triangle")
MEMBER_MAP_LOCALITIES = {"hrtac": 14, "nvta": 9, "cvta": 8,
                         "historic-triangle": 3}
DISTINCT_MAP_LOCALITIES = 31
MEMBER_ROWS = 35  # 14 + 9 + (8 + Ashland town) + 3
SALES_TAX_VIRGINIA_TAX = {
    "hrtac": 200_783_000,
    "nvta": 360_041_000,
    "cvta": 169_851_000,
    "historic-triangle": 30_247_000,
}
NVTA_DISTRIBUTIONS_TOTAL = 131_478_010
NVTA_DISTRIBUTION_RANGE = (659_588, 54_775_929)  # Manassas Park..Fairfax Co

NUMERIC_FIELDS = (
    "rate_percent", "member_map_localities",
    "fy2025_sales_tax_virginia_tax", "fy2025_sales_tax_authority",
    "fy2025_other_revenue", "fy2025_total_revenue",
    "fy2025_distributions", "fy2025_program_expenditure",
    "carry_forward",
)


def _load(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def load_authority_rows() -> list[dict]:
    rows = _load(AUTHORITIES_CSV_PATH)
    for row in rows:
        for field in NUMERIC_FIELDS:
            row[field] = float(row[field]) if row[field] else None
        row["member_map_localities"] = int(row["member_map_localities"])
    return rows


def load_member_rows() -> list[dict]:
    rows = _load(MEMBERS_CSV_PATH)
    for row in rows:
        row["fy2025_distribution"] = (
            float(row["fy2025_distribution"])
            if row["fy2025_distribution"] else None
        )
    return rows


def load_project_rows() -> list[dict]:
    rows = _load(PROJECTS_CSV_PATH)
    for row in rows:
        row["rank"] = int(row["rank"])
        for field in ("authority_amount", "total_cost"):
            row[field] = float(row[field]) if row[field] else None
    return rows


def render_authorities_json(authorities, members, projects) -> str:
    entries = []
    for row in authorities:
        entry = dict(row)
        entry["members"] = [
            m for m in members if m["authority_id"] == row["authority_id"]
        ]
        entry["top_projects"] = [
            p for p in projects if p["authority_id"] == row["authority_id"]
        ]
        entries.append(entry)
    # Slug -> authority ids, so the dialog finds its section(s);
    # Historic Triangle localities carry both hrtac + historic.
    slug_authorities: dict[str, list[str]] = {}
    for member in members:
        if member["slug"]:
            slug_authorities.setdefault(member["slug"], []).append(
                member["authority_id"])
    payload = {
        "description": (
            "Regional authorities FY2025: HRTAC (14 localities), "
            "NVTA (9, 70/30), CVTA (8 map localities + Town of "
            "Ashland, 35/50/15), Historic Triangle Marketing Fund "
            "(3, 50/50) -- 31 distinct map localities. Sales-tax "
            "headline is Virginia Tax net collections; authority "
            "totals include fuels/other taxes, transfers, tolls "
            "and interest, so sales tax is one stream. Authority "
            "money is inside the pooled SYIP allocations -- do "
            "not add the two. Per-locality distributions only "
            "where sourced (NVTA); CVTA/Historic Triangle splits "
            "are not published per locality and stay blank. "
            "Generated from data/regional_authorities.csv + "
            "data/regional_authority_members.csv + "
            "data/regional_authority_projects.csv by "
            "tools/build_data.py; do not edit."
        ),
        "fiscal_year": FISCAL_YEAR,
        "retrieved_at": RETRIEVED_AT,
        "authorities": entries,
        "slug_authorities": slug_authorities,
    }
    return render_web_json(payload)
