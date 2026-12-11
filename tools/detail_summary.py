#!/usr/bin/env python3
"""Compact per-locality detail counters for the website.

The detail card only needs a handful of counters per locality
(latest received dollars, school counters, local-government line,
transportation line). Shipping the four full layer datasets
(~1 MB decoded) on every page load just to fill those counters made
first scroll/selection jank on slow devices, so the counters ship
as this small generated summary and the full datasets load lazily
when a dialog is opened (see assets/app.js).

Generated from the canonical CSVs by tools/build_data.py; the JSON
must never be edited by hand. Per-locality value layout (arrays,
documented in the payload itself):

    received:       [fiscal_year, education_return, local_option,
                     multi_year_total, year_count,
                     [yearly totals, oldest first]]
    schools:        [schools, adm, teachers_fte,
                     sales_tax_per_pupil, total_operations_per_pupil,
                     fiscal_year]
    local_gov:      [fiscal_year, status, spend_total, population]
    transportation: [project_count, syip_allocations,
                     syip_first_year, syip_last_year]
    taxable_sales:  [calendar_year, taxable_sales, rank,
                     per_resident_or_null, population_fiscal_year]
    school_capital: [apa_capital_plus_debt_or_null,
                     apa_per_pupil_or_null,
                     additional_cumulative_through_fy2025_or_null]
                     (fiscal year/status ride local_gov: same APA
                     report)
"""

from __future__ import annotations

from pathlib import Path

from school_capital_data import apa_per_pupil, apa_total
from web_format import render_web_json

REPO_ROOT = Path(__file__).resolve().parent.parent
SUMMARY_JSON_PATH = REPO_ROOT / "data" / "detail_summary.json"


def _num(value):
    return None if value is None else float(value)


def render_detail_summary_json(
    locality_rows: list[dict],
    division_rows: list[dict],
    crosswalk_rows: list[dict],
    local_gov_rows: list[dict],
    transportation_rows: list[dict],
    taxable_sales_rows: list[dict],
    school_capital_rows: list[dict],
) -> str:
    latest_received: dict[str, dict] = {}
    # Multi-year received total for the compare table, so it never
    # needs the full distributions dataset either.
    received_totals: dict[str, list] = {}
    received_yearly: dict[str, list] = {}
    for row in locality_rows:
        current = latest_received.get(row["slug"])
        if current is None or row["fiscal_year"] > current["fiscal_year"]:
            latest_received[row["slug"]] = row
        total = received_totals.setdefault(row["slug"], [0.0, 0])
        total[0] += float(row["education_return"]) + float(row["local_option"])
        total[1] += 1
        received_yearly.setdefault(row["slug"], []).append(
            (row["fiscal_year"],
             float(row["education_return"]) + float(row["local_option"]))
        )
    divisions = {row["division_code"]: row for row in division_rows}
    gov_by_slug = {row["slug"]: row for row in local_gov_rows}
    transport_by_slug = {row["slug"]: row for row in transportation_rows}
    capital_by_slug = {row["slug"]: row for row in school_capital_rows}
    taxable_latest: dict[str, dict] = {}
    for row in taxable_sales_rows:
        current = taxable_latest.get(row["slug"])
        if current is None or row["calendar_year"] > current["calendar_year"]:
            taxable_latest[row["slug"]] = row

    localities: dict[str, dict] = {}
    for cross in crosswalk_rows:
        slug = cross["slug"]
        received = latest_received[slug]
        division = divisions[cross["division_code"]]
        gov = gov_by_slug[slug]
        transport = transport_by_slug[slug]
        taxable = taxable_latest[slug]
        capital = capital_by_slug[slug]
        population = _num(gov["population"])
        localities[slug] = {
            "received": [
                received["fiscal_year"],
                float(received["education_return"]),
                float(received["local_option"]),
                received_totals[slug][0],
                received_totals[slug][1],
                # Yearly totals (oldest first) for the detail-strip
                # sparkline; years are contiguous ending at
                # fiscal_year (validated), so no year list needed.
                [value for _, value in sorted(received_yearly[slug])],
            ],
            "schools": [
                _num(division["schools"]),
                _num(division["adm"]),
                _num(division["teachers_fte"]),
                _num(division["sales_tax_per_pupil"]),
                _num(division["total_operations_per_pupil"]),
                division["fiscal_year"],
            ],
            "local_gov": [
                gov["fiscal_year"],
                gov["status"],
                _num(gov["spend_total"]),
                _num(gov["population"]),
            ],
            "transportation": [
                transport["project_count"],
                _num(transport["syip_allocations"]),
                transport["syip_first_year"],
                transport["syip_last_year"],
            ],
            "taxable_sales": [
                taxable["calendar_year"],
                float(taxable["taxable_sales"]),
                taxable["rank"],
                # Per resident uses the APA population;
                # not-reported localities stay null, never estimated.
                (round(float(taxable["taxable_sales"]) / population, 2)
                 if population else None),
                gov["fiscal_year"],
            ],
            "school_capital": [
                apa_total(capital),
                # Whole dollars: the compare table formats it so.
                (round(apa_per_pupil(capital))
                 if apa_per_pupil(capital) is not None else None),
                capital["cumulative_through_fy2025"],
            ],
        }
    payload = {
        "description": (
            "Compact detail-card counters per locality, generated from "
            "the canonical CSVs by tools/build_data.py; do not edit. "
            "Full layer datasets load lazily when a dialog opens. "
            "received=[fiscal_year, education_return, local_option, "
            "multi_year_total, year_count, yearly_totals]; "
            "schools=[schools, adm, teachers_fte, "
            "sales_tax_per_pupil, total_operations_per_pupil, "
            "fiscal_year]; "
            "local_gov=[fiscal_year, status, spend_total, population]; "
            "transportation=[project_count, syip_allocations, "
            "syip_first_year, syip_last_year]; "
            "taxable_sales=[calendar_year, taxable_sales, rank, "
            "per_resident_or_null, population_fiscal_year]; "
            "school_capital=[apa_capital_plus_debt_or_null, "
            "apa_per_pupil_or_null, "
            "additional_cumulative_through_fy2025_or_null]."
        ),
        "localities": dict(sorted(localities.items())),
    }
    # Columnar + minified: this file is on the critical path.
    return render_web_json(payload)
