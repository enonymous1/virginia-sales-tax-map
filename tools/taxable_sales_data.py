#!/usr/bin/env python3
"""Taxable-sales context dataset: load, render JSON.

data/taxable_sales.csv holds reported taxable sales per locality
for calendar years 2022-2025 from Virginia Tax's "Taxable Sales
Data by Locality" annual workbooks (via the Virginia Open Data
Portal, data.virginia.gov; one dataset per year,
taxable-sales-data-by-locality-year-YYYY). The annual file is a
separate computation from the quarterly files (quarterly sums do
not yield the annual total) and reflects deposits made
February 1 - January 31 for sales in the calendar year, including
audit settlements for prior periods and inter-locality correction
transfers; deposit/refund/bad-check adjustments are not reflected.
data/taxable_sales_top_categories.csv holds the eight largest
dealer NAICS business classifications per locality for the latest
year. data/taxable_sales.json is generated from both by
tools/build_data.py for the website (lazy-loaded dialog).

Extraction: each annual workbook has County and City sheets with
one block per locality (name heading, NAICS rows of
code/classification/dealers/amount, a "<Locality> Total:" row, a
"Miscellaneous and Unidentifiable Total:" row, then a "Total:"
row). The locality total used here is that final "Total:" row
(includes its miscellaneous/unidentifiable dealers); category
rows plus the miscellaneous row sum to it. The last block in each
sheet is followed by All Counties/Cities and Grand Total rows --
do not let them leak into the last locality. Disambiguated names
in the source: Bedford/Fairfax/Franklin/Richmond/Roanoke County
vs City are spelled out; other blocks are bare names joined by
sheet (County sheet = county, City sheet = independent city).
CY2021's file stores amounts as formulas, so the series starts
CY2022. Ranks are computed here (1 = largest reported taxable
sales that year), not published.

Honesty rule: these are dealer-reported taxable sales by business
classification. They do NOT reconcile with the local-option
distributions -- statewide, distributions imply a base roughly
1.4x the reported total (Spotsylvania CY2025 reported $2.44B vs
a $3.09B base implied by its FY2025 local option), plausibly
because remote-seller/marketplace and use-tax sales sourced to
the destination locality are under-captured in the dealer/NAICS
report. Virginia Tax publishes no reconciliation. The site must
never present reported sales as the base the 1% was charged on,
nor multiply them out next to the distribution dollars.
Per-resident figures use the APA FY2025 population from the
local-government layer; the ten not-reported localities show
per-resident as unavailable, never estimated.
"""

from __future__ import annotations

import csv
from pathlib import Path

from web_format import render_web_json

REPO_ROOT = Path(__file__).resolve().parent.parent
TAXABLE_SALES_CSV_PATH = REPO_ROOT / "data" / "taxable_sales.csv"
TOP_CATEGORIES_CSV_PATH = (
    REPO_ROOT / "data" / "taxable_sales_top_categories.csv"
)
TAXABLE_SALES_JSON_PATH = REPO_ROOT / "data" / "taxable_sales.json"

SOURCE_URL = (
    "https://data.virginia.gov/dataset/"
    "taxable-sales-data-by-locality-year-2025"
)
CKAN_SEARCH_URL = (
    "https://data.virginia.gov/api/3/action/package_search"
    "?q=name:taxable-sales-data-by-locality-year-*&rows=100"
)
FIRST_YEAR = 2022
LATEST_YEAR = 2025
TOP_CATEGORIES_PER_LOCALITY = 8
# State-sheet Grand Total per annual workbook, for validation:
# locality totals sum to within ~0.002% of these (the residual is
# sales the state sheet carries outside the locality blocks).
STATE_TOTALS = {
    2022: 129002040312.76,
    2023: 133869304516.04,
    2024: 136397241665.50,
    2025: 139843216119.78,
}


def load_taxable_sales_rows(
    csv_path: Path = TAXABLE_SALES_CSV_PATH,
) -> list[dict]:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["calendar_year"] = int(row["calendar_year"])
        row["dealers"] = int(row["dealers"])
        row["taxable_sales"] = float(row["taxable_sales"])
        row["rank"] = int(row["rank"])
    rows.sort(key=lambda r: (r["locality"], r["calendar_year"]))
    return rows


def load_top_category_rows(
    csv_path: Path = TOP_CATEGORIES_CSV_PATH,
) -> list[dict]:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["calendar_year"] = int(row["calendar_year"])
        row["dealers"] = int(row["dealers"])
        row["amount"] = float(row["amount"])
    rows.sort(key=lambda r: (r["locality"], -r["amount"]))
    return rows


def render_taxable_sales_json(
    rows: list[dict], category_rows: list[dict]
) -> str:
    localities: dict[str, dict] = {}
    for row in rows:
        entry = localities.setdefault(
            row["slug"],
            {"locality": row["locality"], "years": [], "top_categories": []},
        )
        entry["years"].append(
            {
                "calendar_year": row["calendar_year"],
                "dealers": row["dealers"],
                "taxable_sales": row["taxable_sales"],
                "rank": row["rank"],
            }
        )
    for row in category_rows:
        localities[row["slug"]]["top_categories"].append(
            {
                "naics": row["naics"],
                "category": row["category"],
                "dealers": row["dealers"],
                "amount": row["amount"],
            }
        )
    payload = {
        "description": (
            "Reported taxable sales by locality, calendar years "
            f"{FIRST_YEAR}-{LATEST_YEAR}, with the "
            f"{TOP_CATEGORIES_PER_LOCALITY} largest dealer NAICS "
            f"business classifications for {LATEST_YEAR}. Generated "
            "from data/taxable_sales.csv + "
            "data/taxable_sales_top_categories.csv by "
            "tools/build_data.py; do not edit. Dealer-reported "
            "sales by business classification; distributions imply "
            "a larger base (remote/use-tax sales are "
            "under-captured here), so these figures do not "
            "multiply out to the local-option dollars."
        ),
        "source": (
            "Virginia Department of Taxation, Taxable Sales Data "
            "by Locality (annual workbooks via data.virginia.gov)"
        ),
        "source_url": SOURCE_URL,
        "first_year": FIRST_YEAR,
        "latest_year": LATEST_YEAR,
        "state_totals": {
            str(year): total for year, total in STATE_TOTALS.items()
        },
        "localities": dict(sorted(localities.items())),
    }
    return render_web_json(payload)
