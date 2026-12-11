#!/usr/bin/env python3
"""Canonical fiscal-history datasets: load, derive, render JSON.

data/fiscal_history.csv is the hand-verified source of truth for the
dollar figures on the site (one row per fiscal year, from Virginia Tax
annual report Tables 4.1 and 4.3). data/fiscal_history.json is
generated from it by tools/build_data.py for the website.
data/locality_distributions.csv holds the per-locality Table 4.3
distributions (education return + local option) for the same years.

Derived columns are stored in the CSV and checked exactly:
  general_fund_unrestricted = general_fund_column - education return
  k12_total                 = education return + SOQ
(the annual report's General Fund column includes the 1% education
return to localities, so the unrestricted share is a subtraction).
"""

from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path

from web_format import render_web_json

REPO_ROOT = Path(__file__).resolve().parent.parent
FISCAL_CSV_PATH = REPO_ROOT / "data" / "fiscal_history.csv"
FISCAL_JSON_PATH = REPO_ROOT / "data" / "fiscal_history.json"
LOCALITY_CSV_PATH = REPO_ROOT / "data" / "locality_distributions.csv"
LOCALITY_JSON_PATH = REPO_ROOT / "data" / "locality_distributions.json"

# Table 4.1 component columns, in CSV order. Values are net collections
# in dollars (the report rounds to thousands; stored as printed).
COMPONENT_FIELDS = (
    "general_fund_column",
    "commonwealth_transportation_fund",
    "northern_virginia",
    "hampton_roads",
    "central_virginia",
    "historic_triangle",
    "additional_local",
    "local_option",
    "soq",
    "total",
)
FISCAL_FIELDS = (
    "fiscal_year",
    *COMPONENT_FIELDS,
    "education_return_aggregate",
    "general_fund_unrestricted",
    "k12_total",
    "source_pdf_url",
    "source_excel_url",
    "notes",
)
# Components that must sum to the Table 4.1 total (state subtotal is
# general fund + transportation fund + regionals + historic triangle +
# additional local; total adds local option and SOQ).
TOTAL_PARTS = (
    "general_fund_column",
    "commonwealth_transportation_fund",
    "northern_virginia",
    "hampton_roads",
    "central_virginia",
    "historic_triangle",
    "additional_local",
    "local_option",
    "soq",
)
LOCALITY_FIELDS = (
    "fiscal_year",
    "locality",
    "slug",
    "education_return",
    "local_option",
)


def _decimal(value: str) -> Decimal:
    return Decimal(value)


def load_fiscal_rows(csv_path: Path = FISCAL_CSV_PATH) -> list[dict]:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["fiscal_year"] = int(row["fiscal_year"])
        for field in COMPONENT_FIELDS:
            row[field] = int(row[field]) if row[field] else None
        for field in (
            "education_return_aggregate",
            "general_fund_unrestricted",
            "k12_total",
        ):
            row[field] = _decimal(row[field])
    rows.sort(key=lambda r: r["fiscal_year"])
    return rows


def load_locality_rows(csv_path: Path = LOCALITY_CSV_PATH) -> list[dict]:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["fiscal_year"] = int(row["fiscal_year"])
        row["education_return"] = _decimal(row["education_return"])
        row["local_option"] = _decimal(row["local_option"])
    rows.sort(key=lambda r: (r["fiscal_year"], r["locality"]))
    return rows


def derive(row: dict) -> tuple[Decimal, Decimal]:
    """(general_fund_unrestricted, k12_total) from a parsed report row."""
    education = Decimal(str(row["education_return_aggregate"]))
    unrestricted = Decimal(row["general_fund_column"]) - education
    k12 = education + Decimal(row["soq"])
    return unrestricted, k12


def format_billions(value: Decimal | int) -> str:
    """Site display format, e.g. Decimal('3248514350.38') -> '$3.25B'."""
    return f"${Decimal(value) / Decimal(1_000_000_000):.2f}B"


def render_fiscal_json(rows: list[dict]) -> str:
    years = []
    for row in rows:
        year = {"fiscal_year": row["fiscal_year"]}
        for field in COMPONENT_FIELDS:
            year[field] = row[field]
        for field in (
            "education_return_aggregate",
            "general_fund_unrestricted",
            "k12_total",
        ):
            year[field] = float(row[field])
        year["source_pdf_url"] = row["source_pdf_url"]
        year["source_excel_url"] = row["source_excel_url"]
        year["notes"] = row["notes"]
        years.append(year)
    payload = {
        "description": (
            "Virginia general retail sales and use tax net collections by "
            "fiscal year and component. Generated from "
            "data/fiscal_history.csv by tools/build_data.py; do not edit. "
            "Per-locality distributions: data/locality_distributions.csv."
        ),
        "source": "Virginia Department of Taxation annual reports, Tables 4.1 and 4.3",
        "source_url": "https://www.tax.virginia.gov/annual-reports",
        "fiscal_years": years,
    }
    return render_web_json(payload)


def render_locality_json(rows: list[dict]) -> str:
    localities: dict[str, dict] = {}
    for row in rows:
        entry = localities.setdefault(
            row["slug"], {"locality": row["locality"], "years": []}
        )
        entry["years"].append(
            {
                "fiscal_year": row["fiscal_year"],
                "education_return": float(row["education_return"]),
                "local_option": float(row["local_option"]),
            }
        )
    for entry in localities.values():
        entry["years"].sort(key=lambda year: year["fiscal_year"])
    payload = {
        "description": (
            "Per-locality Virginia sales tax distributions by fiscal year: "
            "the state 1% education return (distributed by school-age "
            "population) and the locality's own 1% local option. Generated "
            "from data/locality_distributions.csv by tools/build_data.py; "
            "do not edit."
        ),
        "source": "Virginia Department of Taxation annual reports, Table 4.3",
        "source_url": "https://www.tax.virginia.gov/annual-reports",
        "localities": dict(sorted(localities.items())),
    }
    return render_web_json(payload)
