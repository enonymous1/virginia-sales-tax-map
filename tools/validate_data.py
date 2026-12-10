#!/usr/bin/env python3
"""Validate the rates dataset and its join to the boundary GeoJSON.

Checks (also covered by tests/test_data.py):
  * exactly 133 localities: 95 counties + 38 independent cities
  * no duplicate FIPS codes or slugs
  * tier counts 94 / 28 / 8 / 3 for 5.3 / 6.0 / 6.3 / 7.0 percent
  * components sum to the combined rate for every locality
  * rates.csv and the boundary GeoJSON join 1:1 on FIPS/GEOID
  * data/rates.json is in sync with data/rates.csv
  * fiscal_history.csv years are contiguous, derived columns are exact,
    Table 4.1 components sum to the total, fiscal_history.json in sync
  * locality_distributions.csv has 133 localities per fiscal year,
    joins 1:1 to rates.csv slugs, and sums to the Table 4.3 aggregates;
    locality_distributions.json is in sync with the CSV
  * local_government.csv resolves all 133 localities, exactly the
    known not-reported set carries blank figures, revenue sources
    and spending functions sum to their totals, and
    local_government.json is in sync
  * locality_schools.csv crosswalk resolves all 133 localities to a
    division in school_divisions.csv, joint-division relationships are
    exactly the known exceptions, spending-by-function sums to total
    disbursements, and school_context.json is in sync

Exit code 0 means every check passed.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_data import JSON_PATH, load_rows, render_json  # noqa: E402
from fiscal_data import (  # noqa: E402
    FISCAL_JSON_PATH,
    LOCALITY_JSON_PATH,
    TOTAL_PARTS,
    derive,
    load_fiscal_rows,
    load_locality_rows,
    render_fiscal_json,
    render_locality_json,
)
from local_gov_data import (  # noqa: E402
    EXPECTED_NOT_REPORTED,
    LOCAL_GOV_JSON_PATH,
    LOCAL_GOV_SPEND_FIELDS,
    MO_FIELDS,
    NUMERIC_FIELDS,
    REVENUE_FIELDS,
    SOURCE_URL,
    load_local_gov_rows,
    render_local_gov_json,
)
from school_data import (  # noqa: E402
    EXPECTED_RELATIONSHIPS,
    SCHOOL_JSON_PATH,
    SPEND_FIELDS,
    load_crosswalk_rows,
    load_division_rows,
    render_school_json,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
GEOJSON_PATH = REPO_ROOT / "data" / "virginia-localities.geojson"

EXPECTED_TIERS = {5.3: 94, 6.0: 28, 6.3: 8, 7.0: 3}
EXPECTED_TYPES = {"county": 95, "city": 38}
COMPONENTS = ("state_rate", "local_rate", "regional_rate", "additional_local_rate")


def validate() -> list[str]:
    errors: list[str] = []
    rows = load_rows()

    if len(rows) != 133:
        errors.append(f"expected 133 localities, found {len(rows)}")
    types = Counter(row["locality_type"] for row in rows)
    if dict(types) != EXPECTED_TYPES:
        errors.append(f"locality type counts {dict(types)} != {EXPECTED_TYPES}")
    tiers = Counter(row["combined_rate"] for row in rows)
    if dict(tiers) != EXPECTED_TIERS:
        errors.append(f"tier counts {dict(tiers)} != {EXPECTED_TIERS}")

    for key in ("fips", "slug", "locality"):
        values = [row[key] for row in rows]
        duplicates = [v for v, count in Counter(values).items() if count > 1]
        if duplicates:
            errors.append(f"duplicate {key} values: {sorted(duplicates)}")

    for row in rows:
        component_sum = round(sum(row[field] for field in COMPONENTS), 4)
        if component_sum != row["combined_rate"]:
            errors.append(
                f"{row['locality']}: components sum to {component_sum}, "
                f"combined rate is {row['combined_rate']}"
            )
        if row["grocery_rate"] != 1.0:
            errors.append(f"{row['locality']}: grocery rate {row['grocery_rate']} != 1.0")
        if not row["fips"].startswith("51") or len(row["fips"]) != 5:
            errors.append(f"{row['locality']}: bad FIPS {row['fips']!r}")
        if row["locality_code"] != row["fips"][2:]:
            errors.append(f"{row['locality']}: locality_code != FIPS suffix")

    geojson = json.loads(GEOJSON_PATH.read_text(encoding="utf-8"))
    geo_fips = [f["properties"]["geoid"] for f in geojson["features"]]
    if sorted(geo_fips) != sorted(row["fips"] for row in rows):
        errors.append("boundary GeoJSON and rates.csv do not join 1:1 on FIPS/GEOID")
    if len(set(geo_fips)) != len(geo_fips):
        errors.append("boundary GeoJSON has duplicate GEOIDs")

    if not JSON_PATH.exists() or JSON_PATH.read_text(encoding="utf-8") != render_json(rows):
        errors.append("data/rates.json is stale; run python3 tools/build_data.py")

    errors.extend(_validate_fiscal(rows))
    errors.extend(_validate_local_gov(rows))
    errors.extend(_validate_schools(rows))
    return errors


def _validate_fiscal(rate_rows: list[dict]) -> list[str]:
    errors: list[str] = []
    fiscal = load_fiscal_rows()
    years = [row["fiscal_year"] for row in fiscal]
    if years != list(range(years[0], years[-1] + 1)):
        errors.append(f"fiscal years not contiguous: {years}")
    for row in fiscal:
        year = row["fiscal_year"]
        unrestricted, k12 = derive(row)
        if row["general_fund_unrestricted"] != unrestricted:
            errors.append(f"FY{year}: general_fund_unrestricted != GF column - education")
        if row["k12_total"] != k12:
            errors.append(f"FY{year}: k12_total != education return + SOQ")
        parts = sum(row[field] or 0 for field in TOTAL_PARTS)
        if abs(parts - row["total"]) > 1000:
            errors.append(
                f"FY{year}: components sum to {parts}, total is {row['total']}"
            )
        for field in ("source_pdf_url", "source_excel_url"):
            if not row[field].startswith("https://www.tax.virginia.gov/"):
                errors.append(f"FY{year}: {field} is not a Virginia Tax URL")
    if (
        not FISCAL_JSON_PATH.exists()
        or FISCAL_JSON_PATH.read_text(encoding="utf-8") != render_fiscal_json(fiscal)
    ):
        errors.append("data/fiscal_history.json is stale; run python3 tools/build_data.py")

    locality_rows = load_locality_rows()
    if (
        not LOCALITY_JSON_PATH.exists()
        or LOCALITY_JSON_PATH.read_text(encoding="utf-8")
        != render_locality_json(locality_rows)
    ):
        errors.append(
            "data/locality_distributions.json is stale; "
            "run python3 tools/build_data.py"
        )
    slugs = {row["slug"] for row in rate_rows}
    by_year: dict[int, list[dict]] = {}
    for item in locality_rows:
        by_year.setdefault(item["fiscal_year"], []).append(item)
    if sorted(by_year) != years:
        errors.append(
            f"locality_distributions years {sorted(by_year)} != fiscal years {years}"
        )
    for row in fiscal:
        items = by_year.get(row["fiscal_year"], [])
        if len(items) != 133 or {item["slug"] for item in items} != slugs:
            errors.append(
                f"FY{row['fiscal_year']}: locality distributions do not join "
                "1:1 to rates.csv (133 slugs)"
            )
            continue
        education = sum(item["education_return"] for item in items)
        if abs(education - row["education_return_aggregate"]) > 1:
            errors.append(
                f"FY{row['fiscal_year']}: locality education returns sum to "
                f"{education}, aggregate is {row['education_return_aggregate']}"
            )
        local = sum(item["local_option"] for item in items)
        if abs(local - row["local_option"]) > 1000:
            errors.append(
                f"FY{row['fiscal_year']}: locality local-option sums to {local}, "
                f"Table 4.1 local option is {row['local_option']}"
            )
    return errors


def _validate_local_gov(rate_rows: list[dict]) -> list[str]:
    errors: list[str] = []
    rows = load_local_gov_rows()
    if (
        not LOCAL_GOV_JSON_PATH.exists()
        or LOCAL_GOV_JSON_PATH.read_text(encoding="utf-8")
        != render_local_gov_json(rows)
    ):
        errors.append(
            "data/local_government.json is stale; run python3 tools/build_data.py"
        )
    slugs = {row["slug"] for row in rate_rows}
    if len(rows) != 133 or {row["slug"] for row in rows} != slugs:
        errors.append("local_government.csv does not resolve all 133 localities")
    by_slug = {row["slug"]: row for row in rate_rows}
    not_reported = {row["slug"] for row in rows if row["status"] == "not-reported"}
    if not_reported != EXPECTED_NOT_REPORTED:
        errors.append(
            f"local-government not-reported set {sorted(not_reported)} "
            f"!= {sorted(EXPECTED_NOT_REPORTED)}"
        )
    for row in rows:
        label = row["locality"]
        if by_slug[row["slug"]]["locality_code"] != row["locality_code"]:
            errors.append(f"{label}: locality_code mismatch with rates.csv")
        if row["source_url"] != SOURCE_URL:
            errors.append(f"{label}: source_url is not the APA amended report")
        if row["status"] == "not-reported":
            # Unavailable means blank, never zero-filled or estimated.
            if any(row[field] is not None for field in NUMERIC_FIELDS):
                errors.append(f"{label}: not-reported row carries figures")
            continue
        if row["status"] != "reported":
            errors.append(f"{label}: unknown status {row['status']!r}")
            continue
        if not row["population"] or row["population"] <= 0:
            errors.append(f"{label}: population missing or non-positive")
        revenue = sum(row[field] or 0 for field in REVENUE_FIELDS)
        if abs(revenue - row["revenue_total"]) > 2:
            errors.append(
                f"{label}: revenue sources sum to {revenue}, "
                f"total revenue {row['revenue_total']}"
            )
        mo = sum(row[field] or 0 for field in MO_FIELDS)
        if abs(mo - row["spend_maintenance_operations"]) > 2:
            errors.append(
                f"{label}: M&O functions sum to {mo}, "
                f"M&O total {row['spend_maintenance_operations']}"
            )
        spend = sum(row[field] or 0 for field in LOCAL_GOV_SPEND_FIELDS)
        if abs(spend - row["spend_total"]) > 2:
            errors.append(
                f"{label}: spending mix sums to {spend}, "
                f"total {row['spend_total']}"
            )
        for field in LOCAL_GOV_SPEND_FIELDS:
            if (row[field] or 0) < 0:
                errors.append(f"{label}: negative {field}")
    return errors


def _validate_schools(rate_rows: list[dict]) -> list[str]:
    errors: list[str] = []
    divisions = load_division_rows()
    crosswalk = load_crosswalk_rows()
    if (
        not SCHOOL_JSON_PATH.exists()
        or SCHOOL_JSON_PATH.read_text(encoding="utf-8")
        != render_school_json(divisions, crosswalk)
    ):
        errors.append("data/school_context.json is stale; run python3 tools/build_data.py")
    codes = [row["division_code"] for row in divisions]
    if len(set(codes)) != len(codes):
        errors.append("school_divisions.csv has duplicate division codes")
    by_code = {row["division_code"]: row for row in divisions}
    slugs = {row["slug"] for row in rate_rows}
    if len(crosswalk) != 133 or {row["slug"] for row in crosswalk} != slugs:
        errors.append("locality_schools.csv does not resolve all 133 localities")
    for entry in crosswalk:
        expected = EXPECTED_RELATIONSHIPS.get(entry["slug"], "own")
        if entry["relationship"] != expected:
            errors.append(
                f"{entry['locality']}: relationship {entry['relationship']!r} "
                f"!= {expected!r}"
            )
        if entry["division_code"] not in by_code:
            errors.append(f"{entry['locality']}: unknown division {entry['division_code']}")
        elif by_code[entry["division_code"]]["division_name"] != entry["division_name"]:
            errors.append(f"{entry['locality']}: crosswalk division name mismatch")
    mapped = {entry["division_code"] for entry in crosswalk}
    for row in divisions:
        label = f"division {row['division_code']} {row['division_name']}"
        if not row["adm"] or row["adm"] <= 0:
            errors.append(f"{label}: ADM missing or non-positive")
        if not row["schools"] or row["schools"] < 1:
            errors.append(f"{label}: school count missing")
        if row["sales_tax_receipts"] and row["adm"]:
            implied = row["sales_tax_receipts"] / row["adm"]
            if abs(implied - (row["sales_tax_per_pupil"] or 0)) > 2:
                errors.append(f"{label}: sales tax per pupil inconsistent")
        if row["total_disbursements"] is None:
            # Only Northumberland County (66) did not submit FY2025
            # disbursement/staffing tables; anything else is a data bug.
            if row["division_code"] != 66:
                errors.append(f"{label}: total disbursements missing")
            continue
        spend_sum = sum(row[field] or 0 for field in SPEND_FIELDS)
        if abs(spend_sum - row["total_disbursements"]) > 2:
            errors.append(
                f"{label}: spending by function sums to {spend_sum}, "
                f"total disbursements {row['total_disbursements']}"
            )
        if row["division_code"] in mapped and not row["teachers_fte"]:
            errors.append(f"{label}: teachers FTE missing for a mapped division")
    return errors


def main() -> int:
    errors = validate()
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    fiscal = load_fiscal_rows()
    print(
        "Data validation passed: 133 localities (95 counties, 38 cities), "
        "tiers 94/28/8/3, components sum, boundary join 1:1, rates.json in sync; "
        f"fiscal history FY{fiscal[0]['fiscal_year']}-FY{fiscal[-1]['fiscal_year']} "
        "contiguous, derived exact, locality distributions join and sum; "
        "local-government rows resolve 133 localities with the known "
        "not-reported set blank, revenue/spending sums check; "
        "school crosswalk resolves 133 localities, spending sums check."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
