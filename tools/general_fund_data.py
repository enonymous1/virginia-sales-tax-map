#!/usr/bin/env python3
"""State General Fund actuals dataset: load, render JSON.

data/general_fund.csv holds the FY2025 state General Fund picture
behind the 2.025% sales-tax share, at three levels:

* ``function`` -- audited expenditures by function from the
  Department of Accounts FY2025 Annual Comprehensive Financial
  Report (ACFR), Statement of Revenues, Expenditures, and Changes
  in Fund Balances - Governmental Funds (p. 50), modified accrual.
  Total $34,099,267,000; debt service combines the ACFR principal
  ($27,430,000) and interest ($6,014,000) lines.
* ``service_area`` -- the Comptroller's preliminary (unaudited)
  cash-basis General Fund report for FY2025 (RD451, August 13,
  2025), Expenditures by Function and Significant Service Area
  (p. 12): 41 service areas including each function's "Other"
  bucket, total $34,025,179,000 -- $74,088,000 (about 0.2%) below
  the audited total. The two bases are never mixed in one share:
  function shares use the audited total as denominator,
  service-area shares use the cash-basis total.
* ``context`` -- the scale/caveat figures the dialog quotes: the
  sales-tax General Fund slice itself ($3,248,514,350.38, derived
  in data/fiscal_history.csv from Virginia Tax Tables 4.1/4.3,
  about 9.5% of audited expenditures), individual income tax
  ($21,892,442,000 cash, the pool's largest revenue), transfers
  in/out, the $977,843,000 individual income tax rebate committed
  at June 30, 2025 and issued in FY2026 (not an FY2025
  expenditure, excluded from every denominator), distributions to
  localities and transfers to component units by object (RD451
  p. 11, published in millions), and original/final budget totals
  for reconciling against adopted-budget figures.

Honesty rules: the General Fund is pooled. The sales-tax slice
joins income tax and other revenue, and no specific sales-tax
dollar can be traced to a specific program; the dialog's
pro-rata column only spreads the slice in actual spending
proportions and is labeled illustrative -- it never says the
slice funded any function or service area. Much of the fund
is pass-through aid (about 49% distributions to localities by
object), so function totals are not state operations alone.
The adopted FY2025 operating figure previously quoted on the
site (about $31.8B, House Appropriations biennial overview) is
an adopted-budget operating number, not audited total
expenditures; the two are not the same basis or scope and the
site now quotes the audited actual.
"""

from __future__ import annotations

import csv
from pathlib import Path

from web_format import render_web_json

REPO_ROOT = Path(__file__).resolve().parent.parent
GENERAL_FUND_CSV_PATH = REPO_ROOT / "data" / "general_fund.csv"
GENERAL_FUND_JSON_PATH = REPO_ROOT / "data" / "general_fund.json"

FISCAL_YEAR = 2025
ACFR_PAGE_URL = (
    "https://www.doa.virginia.gov/reports/ACFReport/2025-ACFReport.shtml"
)
ACFR_URL = (
    "https://www.doa.virginia.gov/reports/ACFReport/2025/"
    "G_Major_Governmental_Funds.pdf"
)
RD451_URL = "https://rga.lis.virginia.gov/Published/2025/RD451/PDF"
RETRIEVED_AT = "2026-12-11"

# Guard-tested universe accounting (validator + tests).
AUDITED_TOTAL = 34_099_267_000
CASH_TOTAL = 34_025_179_000
FUNCTION_COUNT = 8
SERVICE_AREA_COUNT = 41
SALES_TAX_SLICE = 3_248_514_350.38


def load_general_fund_rows(
    csv_path: Path = GENERAL_FUND_CSV_PATH,
) -> list[dict]:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["fiscal_year"] = int(row["fiscal_year"])
        amount = float(row["amount"])
        row["amount"] = int(amount) if amount == int(amount) else amount
    return rows


def _web_rows(rows: list[dict], level: str) -> list[dict]:
    # The CSV keeps full provenance per row; the website JSON
    # carries the figures plus basis, with sources at payload level.
    return [
        {
            "function": row["function"],
            "service_area": row["service_area"] or None,
            "amount": row["amount"],
            "basis": row["basis"],
            "notes": row["notes"] or None,
        }
        for row in rows
        if row["level"] == level
    ]


def render_general_fund_json(rows: list[dict]) -> str:
    payload = {
        "description": (
            "Virginia state General Fund FY2025 actuals behind the "
            "2.025% sales-tax share: audited expenditures by "
            "function (Department of Accounts FY2025 ACFR, "
            "modified accrual, total $34,099,267,000), preliminary "
            "unaudited cash-basis expenditures by significant "
            "service area (Comptroller RD451, total "
            "$34,025,179,000), and context figures (the "
            "$3,248,514,350.38 sales-tax slice, about 9.5% of "
            "audited expenditures; income tax; transfers; the "
            "$977,843,000 rebate committed for FY2026 issue, not "
            "an FY2025 expenditure). Generated from "
            "data/general_fund.csv by tools/build_data.py; do not "
            "edit. The General Fund is pooled: no specific "
            "sales-tax dollar can be traced to a specific "
            "program, and any pro-rata spread of the slice is "
            "illustrative only."
        ),
        "fiscal_year": FISCAL_YEAR,
        "audited_total": AUDITED_TOTAL,
        "cash_total": CASH_TOTAL,
        "sales_tax_slice": SALES_TAX_SLICE,
        "acfr_page_url": ACFR_PAGE_URL,
        "acfr_url": ACFR_URL,
        "rd451_url": RD451_URL,
        "retrieved_at": RETRIEVED_AT,
        "functions": _web_rows(rows, "function"),
        "service_areas": _web_rows(rows, "service_area"),
        "context": _web_rows(rows, "context"),
    }
    return render_web_json(
        payload,
        format_note=(
            "Columnar web format (generated; canonical open data "
            "is data/general_fund.csv): functions/service_areas/"
            "context are {columns, rows} tables, dict maps a "
            "column index to a string dictionary (cells are "
            "indices). See tools/web_format.py."
        ),
    )
