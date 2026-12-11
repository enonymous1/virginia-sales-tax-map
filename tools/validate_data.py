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
  * transportation_projects.csv resolves all 133 localities, project
    counts sum to the mapped SYIP universe (retrieved UPCs minus
    canceled minus unmapped district-wide/multi/statewide), phase
    estimates sum to the total estimate, the top-projects CSV is
    capped at eight per locality in estimate order with jurisdiction
    values mapping back to their slug, and
    transportation_projects.json is in sync; the expended-to-date
    top-eight CSV is capped and expended-ordered, blanks stay
    blank, phase sums match their totals, locality cumulatives
    match the aggregate file, and transportation_expended.json
    is in sync
  * taxable_sales.csv resolves 133 localities per calendar year
    CY2022-CY2025, ranks match the totals, locality totals sum to
    the state-sheet Grand Total (within the small unallocated
    residual), top categories are capped at eight per locality in
    amount order summing to no more than the locality total, and
    taxable_sales.json is in sync
  * school_capital.csv resolves all 133 localities, APA figures
    match local_government.csv and VDOE figures match
    school_divisions.csv exactly (the two views overlap and are
    never summed), not-reported stays blank, the eight additional-
    tax profiles sum to the recorded cumulative total with exact
    FY2025 collections only where open data exists, and
    school_capital.json is in sync
  * regional_authorities.csv (HRTAC/NVTA/CVTA/Historic Triangle)
    member rows resolve 31 distinct map localities, sales-tax
    headlines match fiscal_history.csv, NVTA distributions sum to
    RD856 Table 4, CVTA/Historic Triangle per-locality splits stay
    blank (not published), and regional_authorities.json is in sync
  * meals_lodging.csv: 133 localities, meals reported 82 /
    not reported 51 (blank never zero), TOT chart reported 133
    (9 explicit zeros), regional TOT 3% x9 / 1% x6 / 0 x118,
    effective rates recompute from rates.csv, JSON in sync
  * referenda_2026.csv: 47 Nov 3, 2026 voters (32 counties,
    15 cities), 15 passed / 32 failed certified, ordinance
    statuses 5 adopted / 5 pending / 5 unknown, none collecting,
    Washington County scheduled Apr 6, 2027, JSON in sync
  * general_fund.csv audited function rows sum to the ACFR total,
    preliminary cash service-area rows sum to the RD451 total, the
    sales-tax slice matches fiscal_history.csv, and
    general_fund.json is in sync
  * detail_summary.json (compact detail-card counters) is in sync
    with the canonical layer CSVs
  * map_paths.json (precomputed SVG paths) is in sync with the
    canonical boundary GeoJSON
  * source_metadata.json recorded vintages match the school,
    local-government, and transportation datasets (the monthly
    data-refresh watcher compares live sources against it)

Exit code 0 means every check passed.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_data import JSON_PATH, load_rows, render_json  # noqa: E402
from detail_summary import SUMMARY_JSON_PATH, render_detail_summary_json  # noqa: E402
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
from general_fund_data import (  # noqa: E402
    ACFR_PAGE_URL,
    ACFR_URL,
    AUDITED_TOTAL,
    CASH_TOTAL,
    FUNCTION_COUNT,
    GENERAL_FUND_JSON_PATH,
    RD451_URL,
    SALES_TAX_SLICE,
    SERVICE_AREA_COUNT,
    load_general_fund_rows,
    render_general_fund_json,
)
from general_fund_data import (  # noqa: E402
    FISCAL_YEAR as GENERAL_FUND_YEAR,
)
from general_fund_data import (  # noqa: E402
    RETRIEVED_AT as GENERAL_FUND_RETRIEVED_AT,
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
from map_paths import MAP_PATHS_JSON_PATH, render_map_paths_json  # noqa: E402
from meals_lodging_data import (  # noqa: E402
    AS_OF as MEALS_LODGING_AS_OF,
)
from meals_lodging_data import (  # noqa: E402
    MEALS_EXPLICIT_ZERO,
    MEALS_LODGING_JSON_PATH,
    MEALS_NOT_REPORTED,
    MEALS_RANGE,
    MEALS_REPORTED,
    REGIONAL_TOT_COUNTS,
    TOT_CHART_RANGE,
    TOT_CHART_SHA256,
    TOT_CHART_UPDATED,
    TOT_EXPLICIT_ZERO,
    TOT_LOCAL_KNOWN,
    load_meals_lodging_rows,
    render_meals_lodging_json,
)
from referenda_data import (  # noqa: E402
    AS_OF as REFERENDA_AS_OF,
)
from referenda_data import (  # noqa: E402
    CERTIFIED_AT as REFERENDA_CERTIFIED_AT,
)
from referenda_data import (  # noqa: E402
    ELECTION_DATE as REFERENDA_ELECTION_DATE,
)
from referenda_data import (  # noqa: E402
    FAILED as REFERENDA_FAILED,
)
from referenda_data import (  # noqa: E402
    MAP_STATUS_COUNTS as REFERENDA_MAP_COUNTS,
)
from referenda_data import (  # noqa: E402
    ORDINANCE_COUNTS as REFERENDA_ORDINANCE_COUNTS,
)
from referenda_data import (  # noqa: E402
    PASSED as REFERENDA_PASSED,
)
from referenda_data import (  # noqa: E402
    REFERENDA_JSON_PATH,
    VOTED,
    VOTED_CITIES,
    VOTED_COUNTIES,
    load_referenda_rows,
    render_referenda_json,
)
from regional_authorities_data import (  # noqa: E402
    AUTHORITIES_JSON_PATH,
    AUTHORITY_IDS,
    DISTINCT_MAP_LOCALITIES,
    MEMBER_MAP_LOCALITIES,
    MEMBER_ROWS,
    NVTA_DISTRIBUTIONS_TOTAL,
    SALES_TAX_VIRGINIA_TAX,
    load_authority_rows,
    load_member_rows,
    load_project_rows,
    render_authorities_json,
)
from regional_authorities_data import (  # noqa: E402
    FISCAL_YEAR as AUTHORITIES_YEAR,
)
from regional_authorities_data import (  # noqa: E402
    RETRIEVED_AT as AUTHORITIES_RETRIEVED_AT,
)
from school_capital_data import (  # noqa: E402
    ADDITIONAL_CUMULATIVE_TOTAL,
    ADDITIONAL_LOCALITIES,
    APA_EDUCATION_CAPITAL_TOTAL,
    APA_EDUCATION_DEBT_TOTAL,
    APA_NOT_REPORTED_LOCALITIES,
    APA_REPORTED_LOCALITIES,
    CUMULATIVE_SOURCE_URL,
    PITTSYLVANIA_FY2025_COLLECTIONS,
    SCHOOL_CAPITAL_JSON_PATH,
    VDOE_DEBT_TOTAL,
    VDOE_DIVISIONS,
    VDOE_FACILITIES_TOTAL,
    VDOE_REPORTED_DIVISIONS,
    VDOE_ZERO_DEBT_DIVISIONS,
    load_school_capital_rows,
    render_school_capital_json,
)
from school_capital_data import (
    APA_URL as SCHOOL_CAPITAL_APA_URL,
)
from school_capital_data import (  # noqa: E402
    FISCAL_YEAR as SCHOOL_CAPITAL_YEAR,
)
from school_capital_data import (  # noqa: E402
    RETRIEVED_AT as SCHOOL_CAPITAL_RETRIEVED_AT,
)
from school_data import (  # noqa: E402
    BLS_OEWS_URL,
    BLS_OEWS_VINTAGE,
    EXPECTED_RELATIONSHIPS,
    SCHOOL_JSON_PATH,
    SPEND_FIELDS,
    load_crosswalk_rows,
    load_division_rows,
    render_school_json,
)
from taxable_sales_data import (  # noqa: E402
    FIRST_YEAR as TAXABLE_FIRST_YEAR,
)
from taxable_sales_data import (  # noqa: E402
    LATEST_YEAR as TAXABLE_LATEST_YEAR,
)
from taxable_sales_data import (  # noqa: E402
    STATE_TOTALS as TAXABLE_STATE_TOTALS,
)
from taxable_sales_data import (  # noqa: E402
    TAXABLE_SALES_JSON_PATH,
    TOP_CATEGORIES_PER_LOCALITY,
    load_taxable_sales_rows,
    load_top_category_rows,
    render_taxable_sales_json,
)
from transportation_data import (  # noqa: E402
    CANCELED_EXCLUDED,
    EXPENDED_JSON_PATH,
    EXPENDED_RETRIEVED_AT,
    EXPENDED_TOP_ROWS,
    EXPENDED_TOP_TOTAL,
    MAPPED_EXPENDED_TOTAL,
    MAPPED_PROJECTS,
    RETRIEVED_AT,
    RETRIEVED_UNIQUE_UPCS,
    SYIP_FIRST_YEAR,
    SYIP_LAST_YEAR,
    TOP_PROJECTS_PER_LOCALITY,
    TOWN_PROJECTS,
    TRANSPORTATION_JSON_PATH,
    UNMAPPED_EXPENDED_TOTAL,
    UNMAPPED_JURISDICTIONS,
    load_expended_top_rows,
    load_top_project_rows,
    load_transportation_rows,
    render_expended_json,
    render_transportation_json,
    slug_for_jurisdiction,
)
from transportation_data import (  # noqa: E402
    SOURCE_URL as TRANSPORTATION_SOURCE_URL,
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
    map_paths = render_map_paths_json({row["fips"]: row["slug"] for row in rows})
    if not MAP_PATHS_JSON_PATH.exists() or MAP_PATHS_JSON_PATH.read_text(
        encoding="utf-8"
    ) != map_paths:
        errors.append(
            "data/map_paths.json is stale; run python3 tools/build_data.py"
        )

    errors.extend(_validate_fiscal(rows))
    errors.extend(_validate_local_gov(rows))
    errors.extend(_validate_schools(rows))
    errors.extend(_validate_transportation(rows))
    errors.extend(_validate_taxable_sales(rows))
    errors.extend(_validate_school_capital(rows))
    errors.extend(_validate_general_fund())
    errors.extend(_validate_regional_authorities(rows))
    errors.extend(_validate_referenda(rows))
    errors.extend(_validate_meals_lodging(rows))
    summary = render_detail_summary_json(
        load_locality_rows(),
        load_division_rows(),
        load_crosswalk_rows(),
        load_local_gov_rows(),
        load_transportation_rows(),
        load_taxable_sales_rows(),
        load_school_capital_rows(),
    )
    if not SUMMARY_JSON_PATH.exists() or SUMMARY_JSON_PATH.read_text(
        encoding="utf-8"
    ) != summary:
        errors.append(
            "data/detail_summary.json is stale; run python3 tools/build_data.py"
        )
    errors.extend(_validate_source_metadata())
    return errors


def _validate_source_metadata() -> list[str]:
    errors: list[str] = []
    path = REPO_ROOT / "data" / "source_metadata.json"
    try:
        metadata = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return [f"data/source_metadata.json unreadable: {error}"]
    school_years = {row["fiscal_year"] for row in load_division_rows()}
    if school_years != {metadata["schools"]["fiscal_year"]}:
        errors.append(
            f"source_metadata schools fiscal_year "
            f"{metadata['schools']['fiscal_year']} != school_divisions.csv "
            f"{sorted(school_years)}"
        )
    local_gov_rows = load_local_gov_rows()
    local_gov_years = {row["fiscal_year"] for row in local_gov_rows}
    if local_gov_years != {metadata["local_government"]["fiscal_year"]}:
        errors.append(
            f"source_metadata local_government fiscal_year "
            f"{metadata['local_government']['fiscal_year']} != "
            f"local_government.csv {sorted(local_gov_years)}"
        )
    if not SOURCE_URL.endswith(f"/{metadata['local_government']['report_id']}"):
        errors.append(
            "source_metadata local_government report_id does not match "
            "local_gov_data.SOURCE_URL"
        )
    not_reported = sum(1 for row in local_gov_rows if row["status"] == "not-reported")
    if not_reported != metadata["local_government"]["not_reported_localities"]:
        errors.append(
            f"source_metadata not_reported_localities "
            f"{metadata['local_government']['not_reported_localities']} != "
            f"{not_reported} not-reported rows"
        )
    transportation = metadata["transportation"]
    if (transportation["syip_first_year"], transportation["syip_last_year"]) != (
        SYIP_FIRST_YEAR,
        SYIP_LAST_YEAR,
    ):
        errors.append("source_metadata SYIP years != transportation_data constants")
    if transportation["retrieved_at"] != RETRIEVED_AT:
        errors.append("source_metadata retrieved_at != transportation_data.RETRIEVED_AT")
    if transportation["retrieved_unique_upcs"] != RETRIEVED_UNIQUE_UPCS:
        errors.append(
            "source_metadata retrieved_unique_upcs != "
            "transportation_data.RETRIEVED_UNIQUE_UPCS"
        )
    if transportation.get("expended_retrieved_at") != EXPENDED_RETRIEVED_AT:
        errors.append(
            "source_metadata expended_retrieved_at != "
            "transportation_data.EXPENDED_RETRIEVED_AT"
        )
    if transportation.get("expended_mapped_total") != MAPPED_EXPENDED_TOTAL:
        errors.append("source_metadata expended_mapped_total mismatch")
    if transportation.get("expended_unmapped_total") != UNMAPPED_EXPENDED_TOTAL:
        errors.append("source_metadata expended_unmapped_total mismatch")
    if transportation.get("expended_top_rows") != EXPENDED_TOP_ROWS:
        errors.append("source_metadata expended_top_rows mismatch")
    if transportation.get("expended_top_total") != EXPENDED_TOP_TOTAL:
        errors.append("source_metadata expended_top_total mismatch")
    taxable = metadata.get("taxable_sales", {})
    if taxable.get("latest_calendar_year") != TAXABLE_LATEST_YEAR:
        errors.append(
            "source_metadata taxable_sales latest_calendar_year != "
            "taxable_sales_data.LATEST_YEAR"
        )
    if taxable.get("first_calendar_year") != TAXABLE_FIRST_YEAR:
        errors.append(
            "source_metadata taxable_sales first_calendar_year != "
            "taxable_sales_data.FIRST_YEAR"
        )
    bls = metadata.get("bls_oews", {})
    if bls.get("vintage") != BLS_OEWS_VINTAGE or bls.get("source_url") != BLS_OEWS_URL:
        errors.append(
            "source_metadata bls_oews vintage/url != school_data constants"
        )
    boundaries = metadata.get("boundaries", {})
    if boundaries.get("year") != 2025 or "GENZ2025" not in boundaries.get(
        "source_url", ""
    ):
        errors.append(
            "source_metadata boundaries year/url != recorded 2025 file"
        )
    general_fund = metadata.get("general_fund", {})
    if (
        general_fund.get("fiscal_year") != GENERAL_FUND_YEAR
        or general_fund.get("audited_total") != AUDITED_TOTAL
        or general_fund.get("cash_total") != CASH_TOTAL
        or general_fund.get("acfr_page_url") != ACFR_PAGE_URL
        or general_fund.get("acfr_url") != ACFR_URL
        or general_fund.get("rd451_url") != RD451_URL
        or general_fund.get("retrieved_at") != GENERAL_FUND_RETRIEVED_AT
    ):
        errors.append(
            "source_metadata general_fund != general_fund_data constants"
        )
    capital = metadata.get("school_capital", {})
    if (
        capital.get("fiscal_year") != SCHOOL_CAPITAL_YEAR
        or capital.get("apa_education_capital_total")
        != APA_EDUCATION_CAPITAL_TOTAL
        or capital.get("apa_education_debt_total")
        != APA_EDUCATION_DEBT_TOTAL
        or capital.get("apa_reported_localities")
        != APA_REPORTED_LOCALITIES
        or capital.get("vdoe_facilities_total") != VDOE_FACILITIES_TOTAL
        or capital.get("vdoe_debt_total") != VDOE_DEBT_TOTAL
        or capital.get("additional_cumulative_through_fy2025")
        != ADDITIONAL_CUMULATIVE_TOTAL
        or capital.get("apa_url") != SCHOOL_CAPITAL_APA_URL
        or capital.get("cumulative_source_url") != CUMULATIVE_SOURCE_URL
        or capital.get("retrieved_at") != SCHOOL_CAPITAL_RETRIEVED_AT
    ):
        errors.append(
            "source_metadata school_capital != school_capital_data "
            "constants"
        )
    authorities = metadata.get("regional_authorities", {})
    if (
        authorities.get("fiscal_year") != AUTHORITIES_YEAR
        or authorities.get("retrieved_at") != AUTHORITIES_RETRIEVED_AT
        or authorities.get("distinct_map_localities")
        != DISTINCT_MAP_LOCALITIES
        or authorities.get("member_map_localities")
        != MEMBER_MAP_LOCALITIES
        or authorities.get("sales_tax_virginia_tax")
        != SALES_TAX_VIRGINIA_TAX
    ):
        errors.append(
            "source_metadata regional_authorities != "
            "regional_authorities_data constants"
        )
    referenda = metadata.get("referenda_2026", {})
    if (
        referenda.get("as_of") != REFERENDA_AS_OF
        or referenda.get("election_date") != REFERENDA_ELECTION_DATE
        or referenda.get("certified_at") != REFERENDA_CERTIFIED_AT
        or referenda.get("voted") != VOTED
        or referenda.get("passed") != REFERENDA_PASSED
        or referenda.get("failed") != REFERENDA_FAILED
        or referenda.get("ordinance_counts")
        != REFERENDA_ORDINANCE_COUNTS
        or referenda.get("collecting") != 0
    ):
        errors.append(
            "source_metadata referenda_2026 != referenda_data constants"
        )
    meals_lodging = metadata.get("meals_lodging", {})
    if (
        meals_lodging.get("as_of") != MEALS_LODGING_AS_OF
        or meals_lodging.get("tot_chart_updated") != TOT_CHART_UPDATED
        or meals_lodging.get("tot_chart_sha256") != TOT_CHART_SHA256
        or meals_lodging.get("meals_reported") != MEALS_REPORTED
        or meals_lodging.get("meals_not_reported") != MEALS_NOT_REPORTED
    ):
        errors.append(
            "source_metadata meals_lodging != meals_lodging_data constants"
        )
    schools_meta = metadata.get("schools", {})
    if not schools_meta.get("nces_ccd_year") or not schools_meta.get(
        "nutrition_eligibility_date"
    ):
        errors.append(
            "source_metadata schools missing NCES/nutrition sub-vintages"
        )
    return errors


def _validate_referenda(rate_rows: list[dict]) -> list[str]:
    errors: list[str] = []
    rows = load_referenda_rows()
    if (
        not REFERENDA_JSON_PATH.exists()
        or REFERENDA_JSON_PATH.read_text(encoding="utf-8")
        != render_referenda_json(rows)
    ):
        errors.append(
            "data/referenda_2026.json is stale; "
            "run python3 tools/build_data.py"
        )
    slugs = {row["slug"] for row in rate_rows}
    if len({row["slug"] for row in rows}) != len(rows):
        errors.append("referenda_2026.csv duplicate slugs")
    if not {row["slug"] for row in rows} <= slugs:
        errors.append("referenda slug not in rates.csv")
    voted = [r for r in rows if r["election_date"] == REFERENDA_ELECTION_DATE]
    if len(voted) != VOTED:
        errors.append(f"referenda voted {len(voted)} != {VOTED}")
    types = Counter(r["locality_type"] for r in voted)
    if types != Counter({"county": VOTED_COUNTIES, "city": VOTED_CITIES}):
        errors.append(f"referenda voted types {dict(types)}")
    results = Counter(r["result"] for r in rows)
    if results != Counter(
        {"passed": REFERENDA_PASSED, "failed": REFERENDA_FAILED,
         "scheduled": 1}
    ):
        errors.append(f"referenda results {dict(results)}")
    ordinance = Counter(r["ordinance_status"] for r in rows)
    if dict(ordinance) != REFERENDA_ORDINANCE_COUNTS:
        errors.append(f"referenda ordinance counts {dict(ordinance)}")
    map_counts = Counter(r["map_status"] for r in rows)
    map_counts["none"] = 133 - len(rows)
    if dict(map_counts) != REFERENDA_MAP_COUNTS:
        errors.append(f"referenda map counts {dict(map_counts)}")
    for row in rows:
        if row["collecting"] != "no":
            errors.append(f"{row['locality']}: collecting must stay no")
        if row["checked_at"] != REFERENDA_AS_OF:
            errors.append(f"{row['locality']}: checked_at != as-of")
        if row["result"] in ("passed", "failed"):
            yes, no = row["yes_votes"], row["no_votes"]
            if (yes > no) != (row["result"] == "passed"):
                errors.append(f"{row['locality']}: result vs votes")
            pct = round(100 * yes / (yes + no), 2)
            if pct != row["yes_percent"]:
                errors.append(f"{row['locality']}: yes_percent {pct}")
        if row["ordinance_status"] == "adopted" and not row["ordinance_date"]:
            errors.append(f"{row['locality']}: adopted without date")
        if row["result"] == "failed" and row["ordinance_status"] != "not_applicable":
            errors.append(f"{row['locality']}: failed with ordinance status")
    fairfax = next(r for r in rows if r["slug"] == "fairfax-city")
    if "transportation" not in fairfax["purpose"]:
        errors.append("Fairfax City purpose must include transportation")
    others = [r for r in voted if r["slug"] != "fairfax-city"]
    if any(r["purpose"] != "school capital only" for r in others):
        errors.append("non-Fairfax purposes must be school capital only")
    washington = next(r for r in rows if r["slug"] == "washington-county")
    if washington["election_date"] != "2027-04-06":
        errors.append("Washington County election date changed")
    return errors



def _validate_meals_lodging(rate_rows: list[dict]) -> list[str]:
    errors: list[str] = []
    rows = load_meals_lodging_rows()
    if (
        not MEALS_LODGING_JSON_PATH.exists()
        or MEALS_LODGING_JSON_PATH.read_text(encoding="utf-8")
        != render_meals_lodging_json(rows)
    ):
        errors.append(
            "data/meals_lodging.json is stale; "
            "run python3 tools/build_data.py"
        )
    sales = {r["slug"]: r["combined_rate"] for r in rate_rows}
    if len(rows) != 133 or {r["slug"] for r in rows} != set(sales):
        errors.append("meals_lodging.csv must resolve all 133 slugs")
    reported = [r for r in rows if r["meals_reported"] == "yes"]
    if len(reported) != MEALS_REPORTED:
        errors.append(f"meals reported {len(reported)} != {MEALS_REPORTED}")
    if len(rows) - len(reported) != MEALS_NOT_REPORTED:
        errors.append("meals not-reported count changed")
    if sum(r["meals_rate"] == 0 for r in rows) != MEALS_EXPLICIT_ZERO:
        errors.append("meals explicit-zero count changed")
    if sum(r["tot_chart_rate"] == 0 for r in rows) != TOT_EXPLICIT_ZERO:
        errors.append("TOT explicit-zero count changed")
    if sum(r["tot_local_rate"] is not None for r in rows) != TOT_LOCAL_KNOWN:
        errors.append("TOT local-known count changed")
    regional = Counter(
        str(int(r["tot_regional_rate"])) for r in rows
    )
    if dict(regional) != REGIONAL_TOT_COUNTS:
        errors.append(f"regional TOT counts {dict(regional)}")
    meals_values = [r["meals_rate"] for r in reported]
    if (min(meals_values), max(meals_values)) != MEALS_RANGE:
        errors.append("meals reported range changed")
    chart_values = [r["tot_chart_rate"] for r in rows]
    if (min(chart_values), max(chart_values)) != TOT_CHART_RANGE:
        errors.append("TOT chart range changed")
    for row in rows:
        slug = row["slug"]
        # Blank means not reported, never zero.
        if (row["meals_rate"] is None) != (row["meals_reported"] == "no"):
            errors.append(f"{slug}: meals blank/reported mismatch")
        if row["meals_reported"] == "yes" and not row["meals_source"]:
            errors.append(f"{slug}: meals reported without source")
        if row["tot_reported"] != "yes" or row["tot_chart_rate"] is None:
            errors.append(f"{slug}: TOT must be reported for all 133")
        if row["locality_type"] == "county" and row["meals_rate"] is not None \
                and row["meals_rate"] > 6:
            errors.append(f"{slug}: county meals above 6% cap (58.1-3833)")
        expected_meal = (
            round(sales[slug] + row["meals_rate"], 4)
            if row["meals_rate"] is not None else None
        )
        if row["effective_meal_rate"] != expected_meal:
            errors.append(f"{slug}: effective meal rate does not recompute")
        expected_lodging = (
            round(sales[slug] + row["tot_local_rate"]
                  + row["tot_regional_rate"], 4)
            if row["tot_local_rate"] is not None else None
        )
        if row["effective_lodging_rate"] != expected_lodging:
            errors.append(f"{slug}: effective lodging rate does not recompute")
        if row["bed_flat_per_night"] is None or row["bed_flat_per_night"] < 0:
            errors.append(f"{slug}: bed flat must be a separate amount")
    by_slug = {r["slug"]: r for r in rows}
    examples = {
        # slug: (meals, tot_local, regional, flat, eff_meal, eff_lodging)
        "spotsylvania-county": (6, 11, 0, 0, 11.3, 16.3),
        "fairfax-county": (4, 6, 3, 0, 10, 15),
        "york-county": (6, 5, 0, 2, 13, 12),
    }
    for slug, expected in examples.items():
        r = by_slug[slug]
        got = (r["meals_rate"], r["tot_local_rate"],
               r["tot_regional_rate"], r["bed_flat_per_night"],
               r["effective_meal_rate"], r["effective_lodging_rate"])
        if got != expected:
            errors.append(f"{slug}: example stack {got} != {expected}")
    if by_slug["manassas-park-city"]["tot_local_rate"] is not None:
        errors.append("Manassas Park TOT split must stay unverified/blank")
    return errors


def _validate_regional_authorities(rate_rows: list[dict]) -> list[str]:
    errors: list[str] = []
    authorities = load_authority_rows()
    members = load_member_rows()
    projects = load_project_rows()
    if (
        not AUTHORITIES_JSON_PATH.exists()
        or AUTHORITIES_JSON_PATH.read_text(encoding="utf-8")
        != render_authorities_json(authorities, members, projects)
    ):
        errors.append(
            "data/regional_authorities.json is stale; "
            "run python3 tools/build_data.py"
        )
    if tuple(r["authority_id"] for r in authorities) != AUTHORITY_IDS:
        errors.append("regional_authorities.csv authority ids/order changed")
    if len(members) != MEMBER_ROWS:
        errors.append(f"regional member rows {len(members)} != {MEMBER_ROWS}")
    slugs = {r["slug"] for r in rate_rows}
    member_slugs = [m["slug"] for m in members if m["slug"]]
    if not set(member_slugs) <= slugs:
        errors.append("regional member slug not in rates.csv")
    if len(set(member_slugs)) != DISTINCT_MAP_LOCALITIES:
        errors.append(
            f"regional distinct map localities "
            f"{len(set(member_slugs))} != {DISTINCT_MAP_LOCALITIES}"
        )
    for authority in authorities:
        aid = authority["authority_id"]
        rows = [m for m in members if m["authority_id"] == aid]
        mapped = [m for m in rows if m["slug"]]
        if len(mapped) != MEMBER_MAP_LOCALITIES[aid]:
            errors.append(f"{aid} mapped members {len(mapped)}")
        if authority["member_map_localities"] != MEMBER_MAP_LOCALITIES[aid]:
            errors.append(f"{aid} member_map_localities field mismatch")
        if authority["fy2025_sales_tax_virginia_tax"] != (
            SALES_TAX_VIRGINIA_TAX[aid]
        ):
            errors.append(f"{aid} sales tax != fiscal_history headline")
        # Split bar denominator: authority sales (or Virginia Tax
        # headline where authority sales is not published, CVTA)
        # plus other revenue equals total revenue (CVTA rounded).
        sales = authority["fy2025_sales_tax_authority"] or (
            authority["fy2025_sales_tax_virginia_tax"]
            if aid != "historic-triangle" else 0
        )
        if aid == "historic-triangle":
            sales = authority["fy2025_sales_tax_authority"]
        if abs(
            sales + authority["fy2025_other_revenue"]
            - authority["fy2025_total_revenue"]
        ) > 1:
            errors.append(f"{aid} sales + other != total revenue")
        if aid in ("cvta", "historic-triangle", "hrtac"):
            if any(m["fy2025_distribution"] is not None for m in rows):
                errors.append(
                    f"{aid} per-locality distribution present but "
                    "not published per locality (never estimate)"
                )
    nvta = [m for m in members if m["authority_id"] == "nvta"]
    if sum(m["fy2025_distribution"] for m in nvta) != (
        NVTA_DISTRIBUTIONS_TOTAL
    ):
        errors.append("NVTA distributions do not sum to RD856 total")
    if any(
        p["authority_amount"] is None or p["authority_amount"] <= 0
        for p in projects
    ):
        errors.append("regional project authority_amount missing")
    if any(
        p["total_cost"] is not None
        and p["authority_amount"] > p["total_cost"]
        for p in projects
    ):
        errors.append("regional project authority amount exceeds total")
    return errors


def _validate_school_capital(rate_rows: list[dict]) -> list[str]:
    errors: list[str] = []
    rows = load_school_capital_rows()
    if (
        not SCHOOL_CAPITAL_JSON_PATH.exists()
        or SCHOOL_CAPITAL_JSON_PATH.read_text(encoding="utf-8")
        != render_school_capital_json(rows)
    ):
        errors.append(
            "data/school_capital.json is stale; "
            "run python3 tools/build_data.py"
        )
    if len(rows) != 133 or {row["slug"] for row in rows} != {
        row["slug"] for row in rate_rows
    }:
        errors.append("school_capital.csv does not resolve all 133 localities")
        return errors
    if {row["fiscal_year"] for row in rows} != {SCHOOL_CAPITAL_YEAR}:
        errors.append("school_capital.csv fiscal years != recorded year")
    # APA figures must match local_government.csv exactly; the
    # not-reported set stays blank, never zero-filled.
    gov = {row["slug"]: row for row in load_local_gov_rows()}
    reported = [row for row in rows if row["apa_status"] == "reported"]
    not_reported = [row for row in rows if row["apa_status"] != "reported"]
    if len(reported) != APA_REPORTED_LOCALITIES or len(
        not_reported
    ) != APA_NOT_REPORTED_LOCALITIES:
        errors.append(
            f"school_capital APA reported/not-reported "
            f"{len(reported)}/{len(not_reported)} != "
            f"{APA_REPORTED_LOCALITIES}/{APA_NOT_REPORTED_LOCALITIES}"
        )
    for row in rows:
        source = gov[row["slug"]]
        if row["apa_status"] != source["status"]:
            errors.append(f"{row['slug']}: apa_status != local_government.csv")
        for field, source_field in (
            ("apa_education_capital", "capital_education"),
            ("apa_education_debt_service", "debt_education"),
        ):
            expected = source[source_field]
            expected = float(expected) if expected not in ("", None) else None
            if row[field] != expected:
                errors.append(
                    f"{row['slug']}: {field} != local_government.csv "
                    f"{source_field}"
                )
        if row["apa_status"] != "reported" and (
            row["apa_education_capital"] is not None
            or row["apa_education_debt_service"] is not None
        ):
            errors.append(f"{row['slug']}: not-reported APA figures not blank")
    if sum(row["apa_education_capital"] for row in reported) != float(
        APA_EDUCATION_CAPITAL_TOTAL
    ):
        errors.append("school_capital APA capital does not sum to recorded total")
    if sum(row["apa_education_debt_service"] for row in reported) != float(
        APA_EDUCATION_DEBT_TOTAL
    ):
        errors.append("school_capital APA debt does not sum to recorded total")
    # VDOE figures must match school_divisions.csv via the crosswalk;
    # statewide totals count each division once, not per locality.
    divisions = {row["division_code"]: row for row in load_division_rows()}
    crosswalk = {row["slug"]: row for row in load_crosswalk_rows()}
    for row in rows:
        cross = crosswalk[row["slug"]]
        division = divisions[cross["division_code"]]
        if (
            row["division_code"] != cross["division_code"]
            or row["relationship"] != cross["relationship"]
            or row["adm"] != division["adm"]
            or row["vdoe_facilities"] != division["spend_facilities"]
            or row["vdoe_debt_service"] != division["spend_debt_service"]
        ):
            errors.append(
                f"{row['slug']}: VDOE fields != school_divisions.csv/"
                "locality_schools.csv"
            )
    if len(divisions) != VDOE_DIVISIONS:
        errors.append("school_divisions.csv division count != recorded")
    vdoe_reported = [
        row for row in divisions.values()
        if row["spend_facilities"] is not None
    ]
    if len(vdoe_reported) != VDOE_REPORTED_DIVISIONS:
        errors.append("VDOE reported divisions != recorded count")
    if round(sum(row["spend_facilities"] for row in vdoe_reported), 2) != (
        VDOE_FACILITIES_TOTAL
    ):
        errors.append("VDOE facilities does not sum to recorded total")
    if round(sum(row["spend_debt_service"] for row in vdoe_reported), 2) != (
        VDOE_DEBT_TOTAL
    ):
        errors.append("VDOE debt service does not sum to recorded total")
    zero_debt = sum(
        1 for row in vdoe_reported if row["spend_debt_service"] == 0
    )
    if zero_debt != VDOE_ZERO_DEBT_DIVISIONS:
        errors.append(
            f"VDOE zero-debt divisions {zero_debt} != "
            f"{VDOE_ZERO_DEBT_DIVISIONS} (locality-paid debt excluded)"
        )
    # Additional-tax profiles: exactly the eight levying localities
    # (rates.csv additional-local region), cumulative sums to the
    # recorded total, exact FY2025 only where open data exists.
    profiles = [
        row for row in rows if row["cumulative_through_fy2025"] is not None
    ]
    if {row["slug"] for row in profiles} != set(ADDITIONAL_LOCALITIES):
        errors.append("additional-tax profiles != the eight levying localities")
    rates = {row["slug"]: row for row in rate_rows}
    for row in profiles:
        if rates[row["slug"]]["region"] != "additional-local":
            errors.append(f"{row['slug']}: profile but not additional-local rate")
        if row["additional_rate"] != 1.0 or not row["referendum_date"] or not row[
            "referendum_expiry"
        ] or not row["projects"]:
            errors.append(f"{row['slug']}: incomplete additional-tax profile")
    if sum(row["cumulative_through_fy2025"] for row in profiles) != float(
        ADDITIONAL_CUMULATIVE_TOTAL
    ):
        errors.append("additional-tax cumulative does not sum to recorded total")
    fy2025 = [row for row in rows if row["fy2025_collections"] is not None]
    if [row["slug"] for row in fy2025] != ["pittsylvania-county"] or fy2025[
        0
    ]["fy2025_collections"] != PITTSYLVANIA_FY2025_COLLECTIONS:
        errors.append(
            "exact FY2025 additional-tax collections must be "
            "Pittsylvania County only (not open data elsewhere)"
        )
    return errors


def _validate_general_fund() -> list[str]:
    errors: list[str] = []
    rows = load_general_fund_rows()
    if (
        not GENERAL_FUND_JSON_PATH.exists()
        or GENERAL_FUND_JSON_PATH.read_text(encoding="utf-8")
        != render_general_fund_json(rows)
    ):
        errors.append(
            "data/general_fund.json is stale; "
            "run python3 tools/build_data.py"
        )
    if {row["fiscal_year"] for row in rows} != {GENERAL_FUND_YEAR}:
        errors.append("general_fund.csv fiscal years != recorded year")
    functions = [r for r in rows if r["level"] == "function"]
    service = [r for r in rows if r["level"] == "service_area"]
    context = {
        r["service_area"]: r for r in rows if r["level"] == "context"
    }
    if len(functions) != FUNCTION_COUNT:
        errors.append(f"general_fund.csv has {len(functions)} function rows")
    if sum(r["amount"] for r in functions) != AUDITED_TOTAL:
        errors.append("general_fund.csv functions do not sum to ACFR total")
    if len(service) != SERVICE_AREA_COUNT:
        errors.append(
            f"general_fund.csv has {len(service)} service-area rows"
        )
    if sum(r["amount"] for r in service) != CASH_TOTAL:
        errors.append(
            "general_fund.csv service areas do not sum to RD451 total"
        )
    # Service areas reconcile to RD451's published function totals.
    by_function: dict[str, int] = {}
    for row in service:
        by_function[row["function"]] = (
            by_function.get(row["function"], 0) + row["amount"]
        )
    expected = {
        "Education": 14_903_673_000,
        "Individual and Family Services": 10_722_627_000,
        "Administration of Justice": 3_876_512_000,
        "General Government": 2_744_034_000,
        "Resources and Economic Development": 1_066_196_000,
        "Other": 712_137_000,
    }
    if by_function != expected:
        errors.append(
            f"general_fund.csv service-area function totals "
            f"{by_function} != RD451 {expected}"
        )
    for row in functions:
        if row["basis"] != "audited modified accrual":
            errors.append(f"function {row['function']} basis is not audited")
        if row["source_url"] != ACFR_URL:
            errors.append(f"function {row['function']} source is not ACFR")
    for row in service:
        if row["basis"] != "preliminary unaudited cash":
            errors.append(
                f"service area {row['service_area']} basis is not cash"
            )
        if row["source_url"] != RD451_URL:
            errors.append(
                f"service area {row['service_area']} source is not RD451"
            )
    slice_row = context.get(
        "Sales-tax General Fund slice (2.025% unrestricted)"
    )
    fiscal = load_fiscal_rows()
    latest = fiscal[-1]
    if latest["fiscal_year"] != GENERAL_FUND_YEAR:
        errors.append("fiscal_history latest year != general_fund year")
    if not slice_row or slice_row["amount"] != SALES_TAX_SLICE:
        errors.append("general_fund.csv sales-tax slice != recorded slice")
    elif slice_row["amount"] != float(latest["general_fund_unrestricted"]):
        errors.append(
            "general_fund.csv sales-tax slice != fiscal_history.csv "
            "general_fund_unrestricted"
        )
    share = SALES_TAX_SLICE / AUDITED_TOTAL
    if not 0.095 < share < 0.096:
        errors.append(f"sales-tax slice share {share} is not about 9.5%")
    rebate = context.get(
        "Individual income tax rebate (committed, issued FY2026)"
    )
    if not rebate or rebate["amount"] != 977_843_000:
        errors.append("general_fund.csv rebate context != $977,843,000")
    return errors


def _validate_taxable_sales(rate_rows: list[dict]) -> list[str]:
    errors: list[str] = []
    rows = load_taxable_sales_rows()
    category_rows = load_top_category_rows()
    if (
        not TAXABLE_SALES_JSON_PATH.exists()
        or TAXABLE_SALES_JSON_PATH.read_text(encoding="utf-8")
        != render_taxable_sales_json(rows, category_rows)
    ):
        errors.append(
            "data/taxable_sales.json is stale; "
            "run python3 tools/build_data.py"
        )
    slugs = {row["slug"] for row in rate_rows}
    years = list(range(TAXABLE_FIRST_YEAR, TAXABLE_LATEST_YEAR + 1))
    for year in years:
        year_rows = [r for r in rows if r["calendar_year"] == year]
        if len(year_rows) != 133 or {r["slug"] for r in year_rows} != slugs:
            errors.append(
                f"taxable_sales.csv CY{year} does not resolve 133 localities"
            )
            continue
        ranked = sorted(year_rows, key=lambda r: -r["taxable_sales"])
        for index, row in enumerate(ranked):
            if row["rank"] != index + 1:
                errors.append(
                    f"{row['locality']} CY{year}: rank {row['rank']} "
                    f"!= {index + 1} by reported taxable sales"
                )
                break
        total = sum(r["taxable_sales"] for r in year_rows)
        state_total = TAXABLE_STATE_TOTALS[year]
        # Locality blocks sum to the state Grand Total minus a
        # small unallocated residual (<0.01% observed).
        if not 0 <= state_total - total < state_total * 0.001:
            errors.append(
                f"taxable_sales.csv CY{year} locality sum {total} "
                f"does not reconcile with state total {state_total}"
            )
        for row in year_rows:
            if row["taxable_sales"] <= 0 or row["dealers"] <= 0:
                errors.append(
                    f"{row['locality']} CY{year}: non-positive "
                    "taxable sales or dealer count"
                )
    totals = {
        r["slug"]: r["taxable_sales"]
        for r in rows if r["calendar_year"] == TAXABLE_LATEST_YEAR
    }
    by_slug: dict[str, list[dict]] = {}
    for item in category_rows:
        by_slug.setdefault(item["slug"], []).append(item)
        if item["calendar_year"] != TAXABLE_LATEST_YEAR:
            errors.append(
                f"top category for {item['slug']} is not "
                f"CY{TAXABLE_LATEST_YEAR}"
            )
    if set(by_slug) != slugs:
        errors.append("taxable_sales_top_categories.csv does not cover 133")
    for slug, items in by_slug.items():
        if len(items) != TOP_CATEGORIES_PER_LOCALITY:
            errors.append(f"{slug}: top-category count is not the cap")
        amounts = [item["amount"] for item in items]
        if amounts != sorted(amounts, reverse=True):
            errors.append(f"{slug}: top categories are not in amount order")
        if slug in totals and sum(amounts) > totals[slug] + 1:
            errors.append(
                f"{slug}: top categories sum past the locality total"
            )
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


def _validate_transportation(rate_rows: list[dict]) -> list[str]:
    errors: list[str] = []
    rows = load_transportation_rows()
    top_rows = load_top_project_rows()
    if (
        not TRANSPORTATION_JSON_PATH.exists()
        or TRANSPORTATION_JSON_PATH.read_text(encoding="utf-8")
        != render_transportation_json(rows, top_rows)
    ):
        errors.append(
            "data/transportation_projects.json is stale; "
            "run python3 tools/build_data.py"
        )
    slugs = {row["slug"] for row in rate_rows}
    if len(rows) != 133 or {row["slug"] for row in rows} != slugs:
        errors.append("transportation_projects.csv does not resolve 133 localities")
    by_slug = {row["slug"]: row for row in rate_rows}
    # Universe accounting: every retrieved UPC is mapped, canceled,
    # or listed unmapped -- nothing silently dropped.
    unmapped = sum(UNMAPPED_JURISDICTIONS.values())
    if MAPPED_PROJECTS + CANCELED_EXCLUDED + unmapped != RETRIEVED_UNIQUE_UPCS:
        errors.append("SYIP universe accounting does not sum to retrieved UPCs")
    if sum(row["project_count"] for row in rows) != MAPPED_PROJECTS:
        errors.append("transportation project counts do not sum to mapped total")
    if sum(row["canceled_excluded_count"] for row in rows) != CANCELED_EXCLUDED:
        errors.append("canceled-excluded counts do not sum to the known total")
    if sum(row["town_project_count"] for row in rows) != TOWN_PROJECTS:
        errors.append("town project counts do not sum to the known total")
    zero = {row["slug"] for row in rows if row["project_count"] == 0}
    if zero != {"franklin-city"}:
        errors.append(f"zero-project localities {sorted(zero)} != ['franklin-city']")
    for row in rows:
        label = row["locality"]
        if by_slug[row["slug"]]["locality_code"] != row["locality_code"]:
            errors.append(f"{label}: locality_code mismatch with rates.csv")
        if (row["syip_first_year"], row["syip_last_year"]) != (
            SYIP_FIRST_YEAR,
            SYIP_LAST_YEAR,
        ):
            errors.append(f"{label}: SYIP years are not FY2027-FY2032")
        if row["retrieved_at"] != RETRIEVED_AT:
            errors.append(f"{label}: retrieved_at is not {RETRIEVED_AT}")
        if row["source_url"] != TRANSPORTATION_SOURCE_URL:
            errors.append(f"{label}: source_url is not the SYIP project list")
        phases = row["estimate_pe"] + row["estimate_rw"] + row["estimate_cn"]
        # Per-project rounding to whole dollars in the aggregate.
        if abs(phases - row["total_estimate"]) > max(row["project_count"], 1):
            errors.append(
                f"{label}: phase estimates sum to {phases}, "
                f"total estimate {row['total_estimate']}"
            )
        for field in (
            "total_estimate",
            "total_allocations",
            "syip_allocations",
            "total_expenditures",
        ):
            if row[field] < 0:
                errors.append(f"{label}: negative {field}")
        if row["town_project_count"] > row["project_count"]:
            errors.append(f"{label}: town projects exceed project count")
    locality_slugs = {row["locality"]: row["slug"] for row in rate_rows}
    top_by_slug: dict[str, list[dict]] = {}
    for item in top_rows:
        top_by_slug.setdefault(item["slug"], []).append(item)
        if slug_for_jurisdiction(item["jurisdiction_desc"], locality_slugs) != (
            item["slug"]
        ):
            errors.append(
                f"top project UPC {item['upc']}: jurisdiction "
                f"{item['jurisdiction_desc']!r} does not map to {item['slug']}"
            )
        if item["status"] == "Canceled":
            errors.append(f"top project UPC {item['upc']}: canceled project listed")
    upcs = [item["upc"] for item in top_rows]
    if len(set(upcs)) != len(upcs):
        errors.append("transportation_top_projects.csv has duplicate UPCs")
    counts = {row["slug"]: row["project_count"] for row in rows}
    for slug, items in top_by_slug.items():
        if slug not in slugs:
            errors.append(f"top projects for unknown slug {slug}")
            continue
        if len(items) != min(TOP_PROJECTS_PER_LOCALITY, counts[slug]):
            errors.append(f"{slug}: top-project count is not the capped count")
        if [item["rank"] for item in items] != list(range(1, len(items) + 1)):
            errors.append(f"{slug}: top-project ranks are not contiguous")
        estimates = [item["estimate"] for item in items]
        if estimates != sorted(estimates, reverse=True):
            errors.append(f"{slug}: top projects are not in estimate order")
    for slug in slugs - set(top_by_slug):
        if counts.get(slug, 0) != 0:
            errors.append(f"{slug}: projects counted but no top projects listed")
    errors.extend(_validate_expended(rows, rate_rows))
    return errors


def _validate_expended(rows: list[dict], rate_rows: list[dict]) -> list[str]:
    """Expended-to-date snapshot: top-eight by TOTAL_EXPEND.

    Cumulatives must match the aggregate file (the December 11,
    2026 re-retrieval reproduced it exactly); blanks in the
    source stay blank; anomalies (expended over estimate, blank
    allocations) are counted and pinned, never cleaned away.
    """
    errors: list[str] = []
    expended = load_expended_top_rows()
    if (
        not EXPENDED_JSON_PATH.exists()
        or EXPENDED_JSON_PATH.read_text(encoding="utf-8")
        != render_expended_json(rows, expended)
    ):
        errors.append(
            "data/transportation_expended.json is stale; "
            "run python3 tools/build_data.py"
        )
    if len(expended) != EXPENDED_TOP_ROWS:
        errors.append(
            f"expended top projects {len(expended)} != {EXPENDED_TOP_ROWS}"
        )
    if sum(item["expenditures"] for item in expended) != EXPENDED_TOP_TOTAL:
        errors.append("expended top-eight total != recorded total")
    if sum(row["total_expenditures"] for row in rows) != MAPPED_EXPENDED_TOTAL:
        errors.append("locality cumulative expended != mapped total")
    locality_slugs = {row["locality"]: row["slug"] for row in rate_rows}
    counts = {row["slug"]: row["project_count"] for row in rows}
    by_slug: dict[str, list[dict]] = {}
    for item in expended:
        by_slug.setdefault(item["slug"], []).append(item)
        if slug_for_jurisdiction(item["jurisdiction_desc"], locality_slugs) != (
            item["slug"]
        ):
            errors.append(
                f"expended UPC {item['upc']}: jurisdiction "
                f"{item['jurisdiction_desc']!r} does not map to {item['slug']}"
            )
        if item["status"] == "Canceled":
            errors.append(f"expended UPC {item['upc']}: canceled project listed")
        for field in ("expenditures", "estimate"):
            if item[field] < 0:
                errors.append(f"expended UPC {item['upc']}: negative {field}")
        for phases, total in (
            (
                ("expenditures_pe", "expenditures_rw", "expenditures_cn"),
                "expenditures",
            ),
            (("estimate_pe", "estimate_rw", "estimate_cn"), "estimate"),
        ):
            values = [item[field] for field in phases]
            if all(value is not None for value in values):
                # Per-field rounding to whole dollars.
                if abs(sum(values) - item[total]) > 2:
                    errors.append(
                        f"expended UPC {item['upc']}: {total} phases "
                        f"sum to {sum(values)}, total {item[total]}"
                    )
            elif item[total] != 0:
                errors.append(
                    f"expended UPC {item['upc']}: blank {total} phase "
                    f"on a nonzero total"
                )
    upcs = [item["upc"] for item in expended]
    if len(set(upcs)) != len(upcs):
        errors.append("transportation_expended_top_projects.csv has duplicate UPCs")
    for slug, items in by_slug.items():
        if slug not in counts:
            errors.append(f"expended projects for unknown slug {slug}")
            continue
        if len(items) != min(TOP_PROJECTS_PER_LOCALITY, counts[slug]):
            errors.append(f"{slug}: expended count is not the capped count")
        if [item["rank"] for item in items] != list(range(1, len(items) + 1)):
            errors.append(f"{slug}: expended ranks are not contiguous")
        amounts = [item["expenditures"] for item in items]
        if amounts != sorted(amounts, reverse=True):
            errors.append(f"{slug}: expended projects are not in expended order")
    for slug, count in counts.items():
        if count and slug not in by_slug:
            errors.append(f"{slug}: projects counted but no expended projects")
    # Pinned anomaly counts on the rounded CSV (exact-source
    # mapped-universe counts live in transportation_data).
    over_estimate = sum(
        1 for item in expended if item["expenditures"] > item["estimate"]
    )
    if over_estimate != 68:
        errors.append(f"expended-over-estimate top rows {over_estimate} != 68")
    blank_allocations = sum(
        1 for item in expended if item["allocations"] is None
    )
    if blank_allocations != 35:
        errors.append(f"blank-allocation top rows {blank_allocations} != 35")
    completed = sum(
        1 for item in expended if item["status"] == "Construction Completed"
    )
    waiting = sum(
        1 for item in expended if item["status"] == "Waiting Financial Closure"
    )
    if (completed, waiting) != (199, 150):
        errors.append(
            f"completed/waiting top rows {(completed, waiting)} != (199, 150)"
        )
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
        "school crosswalk resolves 133 localities, spending sums check; "
        "transportation aggregates resolve 133 localities and sum to "
        "the mapped SYIP universe, top projects capped and ordered, "
        "expended-to-date top-eight snapshot cumulatives match; "
        "taxable sales resolve 133 localities per CY2022-CY2025, "
        "ranks and state totals check, top categories capped; "
        "school capital APA/VDOE figures match their source CSVs and "
        "additional-tax profiles sum to the recorded cumulative; "
        "referenda 47 voted / 15 passed / 32 failed, none collecting; "
        "meals reported 82/133 (blank not zero), TOT chart 133/133; "
        "regional authorities resolve 31 map localities with sourced "
        "distributions only; General Fund functions/service areas sum "
        "to the ACFR/RD451 "
        "totals and the sales-tax slice matches fiscal history."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
