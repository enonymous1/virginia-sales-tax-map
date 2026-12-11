#!/usr/bin/env python3
"""Meals + lodging stacking layer: load, render JSON.

data/meals_lodging.csv holds all 133 map localities with the two
local excise taxes that stack on the general sales tax: the meals
(food and beverage) tax and the transient occupancy tax (TOT).
Components are modeled separately -- meals / TOT-local /
TOT-regional / flat bed tax / effective -- with source and
reported flags per component.

Sources, softened to what each can actually support:
* Virginia Tax's Local Tax Rates Survey is property-tax only; it
  is not a meals/lodging source.
* Lodging: Virginia Tax "Virginia Localities Transient Occupancy
  Tax Rate Chart" (Excel, site label updated Jul 28, 2026; sheet
  header still reads "As of July 1, 2025" and some rows carry
  Jul 1, 2026 effective dates). Statutory publication duty:
  Va. Code 58.1-210.1 / Tax Bulletin 23-5 -- localities report
  their county/city/town rates; unreported changes lag. The
  chart profiles all 133 map localities (9 explicit zeros,
  range 0-15%) plus ~194 town rows and conditional rows
  (Richmond TID +2% for 40+ room hotels, Sandbridge 10.5%).
  Footnotes carry the flat bed taxes ($1/$1.25/$2/$3 per night)
  and mark the six Hampton Roads cities whose chart rate
  includes the 1% regional TOT. Inclusion of the 3% Northern
  Virginia regional TOT varies by row (Fairfax City/Manassas
  chart rates are local-only; Arlington's chart rate omits its
  0.25% tourism piece), so tot_chart_includes_regional is
  recorded per row and local/effective rates are left blank
  where the split could not be verified (Manassas Park).
* Meals: Weldon Cooper Center Virginia Local Tax Rates 2025
  excise table (109 rows: 79 counties, 29 cities, 1 town;
  meals reported for 81 of the 133 map localities). Blank or
  absent means not reported, never zero; the vintage is stale
  for 2026 changes. Five locality-verified overrides are
  layered on top (Spotsylvania, Fairfax County, York,
  Williamsburg, Fairfax City), each noted in the row.
* VRLTA Meals & Lodging Tax Study (Jan 2026, data as of Nov
  2025) was used only as a cross-check; its "effective TOT"
  is local-only for several Northern Virginia localities, so
  it is not a dataset source.

Law: county meals tax capped at 6% (58.1-3833); city/town
meals taxes uncapped by that section. County TOT has no rate
cap in current 58.1-3819 -- the 2-5% band is earmarked for
tourism (pre-2020 uses grandfathered), above 5% unrestricted.
James City/York add a flat $2/night (58.1-3823(C)). Regional
TOT: 3% Northern Virginia (58.1-1743(A) + 58.1-1744 for the
other NVTA members) and 1% in the six-city Hampton Roads
transportation district (58.1-1743(B)) -- neither follows the
sales-tax region field (11 Hampton Roads sales localities,
14 HRTAC members, 6 regional-TOT cities). Towns inside
counties may levy their own meals/TOT on top of or instead of
the county tax (e.g. Fairfax County's tax excludes Clifton,
Herndon, Vienna); this dataset is county/city level only.
Accommodations intermediaries collect/remit TOT since
Oct 1, 2022 (58.1-3826).
"""

from __future__ import annotations

import csv
from pathlib import Path

from web_format import render_web_json

REPO_ROOT = Path(__file__).resolve().parent.parent
MEALS_LODGING_CSV_PATH = REPO_ROOT / "data" / "meals_lodging.csv"
MEALS_LODGING_JSON_PATH = REPO_ROOT / "data" / "meals_lodging.json"

AS_OF = "2026-12-11"
TOT_CHART_UPDATED = "2026-07-28"
TOT_CHART_URL = (
    "https://www.tax.virginia.gov/sites/default/files/inline-files/"
    "transient-occupancy-tax-rate-chart_18.xlsx"
)
TOT_CHART_PAGE_URL = "https://www.tax.virginia.gov/facts-figures"
TOT_CHART_SHA256 = (
    "d73cc122987f53dbd0712440bbdcb3cbc698c1267d689bf91759e9ba3bfe98d1"
)
COOPER_URL = "https://www.coopercenter.org/virginia-local-tax-rates"
COOPER_TABLE_URL = (
    "https://www.coopercenter.org/"
    "meals-transient-occupancy-cigarette-and-admissions-excise-taxes"
)
# Guard-tested universe accounting (validator + tests).
LOCALITIES = 133
MEALS_REPORTED = 82
MEALS_NOT_REPORTED = 51
MEALS_EXPLICIT_ZERO = 10
TOT_REPORTED = 133
TOT_EXPLICIT_ZERO = 9
TOT_LOCAL_KNOWN = 132  # Manassas Park split unverified
REGIONAL_TOT_COUNTS = {"3": 9, "1": 6, "0": 118}
MEALS_RANGE = (0.0, 10.0)
TOT_CHART_RANGE = (0.0, 15.0)

NUMERIC_FIELDS = (
    "meals_rate",
    "tot_chart_rate",
    "tot_local_rate",
    "tot_regional_rate",
    "bed_flat_per_night",
    "effective_meal_rate",
    "effective_lodging_rate",
)


def load_meals_lodging_rows() -> list[dict]:
    with MEALS_LODGING_CSV_PATH.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        for field in NUMERIC_FIELDS:
            row[field] = float(row[field]) if row[field] else None
    return rows


def render_meals_lodging_json(rows: list[dict]) -> str:
    payload = {
        "description": (
            "Meals + lodging stacking by locality as of Dec 11, 2026. "
            "Meals tax: Weldon Cooper Center 2025 excise table "
            "(reported for 81 of 133 map localities) plus five "
            "locality-verified overrides; blank = not reported, "
            "never zero (82 reported, 51 not reported, 10 explicit "
            "zeros; reported range 0-10%). Lodging TOT: Virginia "
            "Tax Transient Occupancy Tax Rate Chart (Excel, updated "
            "Jul 28, 2026; sheet header still Jul 1, 2025), all 133 "
            "reported incl. 9 explicit zeros, chart range 0-15%, "
            "with flat bed taxes from chart footnotes kept separate "
            "from percentage rates. Regional TOT (3% Northern "
            "Virginia, 1% six Hampton Roads district cities, Va. "
            "Code 58.1-1743/1744) is modeled separately; chart "
            "inclusion varies by row and is flagged per locality. "
            "Effective rates add the general sales tax; the flat "
            "bed tax is never folded into a percentage. Generated "
            "from data/meals_lodging.csv by tools/build_data.py; "
            "do not edit."
        ),
        "as_of": AS_OF,
        "counts": {
            "localities": LOCALITIES,
            "meals_reported": MEALS_REPORTED,
            "meals_not_reported": MEALS_NOT_REPORTED,
            "tot_reported": TOT_REPORTED,
            "tot_local_known": TOT_LOCAL_KNOWN,
        },
        "localities": rows,
    }
    return render_web_json(payload)
