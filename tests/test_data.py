"""Dataset integrity: counts, tiers, components, joins, generated sync."""

import json
import sys
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

from build_data import load_rows, render_json  # noqa: E402
from detail_summary import render_detail_summary_json  # noqa: E402
from fiscal_data import (  # noqa: E402
    TOTAL_PARTS,
    derive,
    load_fiscal_rows,
    load_locality_rows,
    render_fiscal_json,
    render_locality_json,
)
from general_fund_data import (  # noqa: E402
    AUDITED_TOTAL,
    CASH_TOTAL,
    SALES_TAX_SLICE,
    load_general_fund_rows,
    render_general_fund_json,
)
from local_gov_data import (  # noqa: E402
    EXPECTED_NOT_REPORTED,
    LOCAL_GOV_SPEND_FIELDS,
    MO_FIELDS,
    NUMERIC_FIELDS,
    REVENUE_FIELDS,
    load_local_gov_rows,
    render_local_gov_json,
)
from map_paths import render_map_paths_json  # noqa: E402
from meals_lodging_data import (  # noqa: E402
    load_meals_lodging_rows,
    render_meals_lodging_json,
)
from referenda_data import (  # noqa: E402
    MAP_STATUS_COUNTS,
    ORDINANCE_COUNTS,
    load_referenda_rows,
    render_referenda_json,
)
from regional_authorities_data import (  # noqa: E402
    DISTINCT_MAP_LOCALITIES,
    MEMBER_MAP_LOCALITIES,
    NVTA_DISTRIBUTION_RANGE,
    NVTA_DISTRIBUTIONS_TOTAL,
    SALES_TAX_VIRGINIA_TAX,
    load_authority_rows,
    load_member_rows,
    load_project_rows,
    render_authorities_json,
)
from school_capital_data import (  # noqa: E402
    ADDITIONAL_CUMULATIVE_TOTAL,
    ADDITIONAL_LOCALITIES,
    APA_EDUCATION_CAPITAL_TOTAL,
    APA_EDUCATION_DEBT_TOTAL,
    PITTSYLVANIA_FY2025_COLLECTIONS,
    VDOE_DEBT_TOTAL,
    VDOE_FACILITIES_TOTAL,
    VDOE_ZERO_DEBT_DIVISIONS,
    apa_per_pupil,
    apa_total,
    load_school_capital_rows,
    render_school_capital_json,
)
from school_data import (  # noqa: E402
    BLS_OEWS_VINTAGE,
    EXPECTED_RELATIONSHIPS,
    PAYROLL_ROLES,
    SPEND_FIELDS,
    estimate_payroll,
    load_crosswalk_rows,
    load_division_rows,
    render_school_json,
)
from taxable_sales_data import (  # noqa: E402
    STATE_TOTALS as TAXABLE_STATE_TOTALS,
)
from taxable_sales_data import (  # noqa: E402
    load_taxable_sales_rows,
    load_top_category_rows,
    render_taxable_sales_json,
)
from transportation_data import (  # noqa: E402
    CANCELED_EXCLUDED,
    EXPENDED_RETRIEVED_AT,
    EXPENDED_TOP_ROWS,
    EXPENDED_TOP_TOTAL,
    GA_CODED_ACTUALS_UNCODED_PERCENT,
    MAPPED_EXPENDED_TOTAL,
    MAPPED_PROJECTS,
    RETRIEVED_UNIQUE_UPCS,
    TOP_PROJECTS_PER_LOCALITY,
    TOWN_PROJECTS,
    UNMAPPED_EXPENDED_TOTAL,
    UNMAPPED_JURISDICTIONS,
    load_expended_top_rows,
    load_top_project_rows,
    load_transportation_rows,
    render_expended_json,
    render_transportation_json,
    slug_for_jurisdiction,
)
from validate_data import validate  # noqa: E402
from web_format import decode_payload, encode_payload  # noqa: E402

ROWS = load_rows()
BY_SLUG = {row["slug"]: row for row in ROWS}


def test_exactly_133_localities():
    assert len(ROWS) == 133


def test_county_city_split():
    assert Counter(row["locality_type"] for row in ROWS) == {"county": 95, "city": 38}


def test_tier_counts():
    assert Counter(row["combined_rate"] for row in ROWS) == {
        5.3: 94,
        6.0: 28,
        6.3: 8,
        7.0: 3,
    }


def test_no_duplicates():
    for key in ("fips", "slug", "locality"):
        values = [row[key] for row in ROWS]
        assert len(set(values)) == len(values), key


def test_components_sum_to_combined():
    for row in ROWS:
        total = (
            row["state_rate"]
            + row["local_rate"]
            + row["regional_rate"]
            + row["additional_local_rate"]
        )
        assert round(total, 4) == row["combined_rate"], row["locality"]


def test_base_components_everywhere():
    for row in ROWS:
        assert row["state_rate"] == 4.3, row["locality"]
        assert row["local_rate"] == 1.0, row["locality"]
        assert row["grocery_rate"] == 1.0, row["locality"]


def test_known_localities():
    # Spot checks against the official Virginia Tax tier lists, including
    # the traps: same-name county/city pairs and Mecklenburg staying 5.3.
    expected = {
        "spotsylvania-county": 5.3,
        "mecklenburg-county": 5.3,
        "fairfax-county": 6.0,
        "fairfax-city": 6.0,
        "richmond-city": 6.0,
        "richmond-county": 5.3,
        "charles-city-county": 6.0,
        "franklin-city": 6.0,
        "franklin-county": 5.3,
        "danville-city": 6.3,
        "northampton-county": 6.3,
        "williamsburg-city": 7.0,
        "james-city-county": 7.0,
        "york-county": 7.0,
        "bedford-county": 5.3,
    }
    for slug, rate in expected.items():
        assert BY_SLUG[slug]["combined_rate"] == rate, slug
    assert "bedford-city" not in BY_SLUG


def test_region_membership_counts():
    assert Counter(row["region"] for row in ROWS) == {
        "general": 94,
        "northern-virginia": 9,
        "central-virginia": 8,
        "hampton-roads": 11,
        "additional-local": 8,
        "historic-triangle": 3,
    }


def test_boundary_join_one_to_one():
    geojson = json.loads(
        (REPO_ROOT / "data" / "virginia-localities.geojson").read_text(encoding="utf-8")
    )
    geo_fips = sorted(f["properties"]["geoid"] for f in geojson["features"])
    assert geo_fips == sorted(row["fips"] for row in ROWS)
    for feature in geojson["features"]:
        assert feature["geometry"]["type"] in ("Polygon", "MultiPolygon")


def test_generated_json_in_sync():
    current = (REPO_ROOT / "data" / "rates.json").read_text(encoding="utf-8")
    assert current == render_json(ROWS)


def test_validate_data_clean():
    assert validate() == []


FISCAL = load_fiscal_rows()
LOCALITY_DISTRIBUTIONS = load_locality_rows()


def test_fiscal_history_years_contiguous():
    assert [row["fiscal_year"] for row in FISCAL] == [2021, 2022, 2023, 2024, 2025]


def test_fiscal_derived_math_exact():
    for row in FISCAL:
        unrestricted, k12 = derive(row)
        assert row["general_fund_unrestricted"] == unrestricted, row["fiscal_year"]
        assert row["k12_total"] == k12, row["fiscal_year"]


def test_fiscal_components_sum_to_total():
    for row in FISCAL:
        parts = sum(row[field] or 0 for field in TOTAL_PARTS)
        assert abs(parts - row["total"]) <= 1000, row["fiscal_year"]


def test_fiscal_known_figures():
    # Spot checks against the annual reports (Table 4.1/4.3), including
    # the FY2023-FY2025 figures already published on the site.
    by_year = {row["fiscal_year"]: row for row in FISCAL}
    assert by_year[2021]["total"] == 7_935_765_000
    assert by_year[2022]["total"] == 8_810_274_000
    assert by_year[2025]["total"] == 9_487_074_000
    assert by_year[2025]["general_fund_column"] == 4_812_737_000
    assert by_year[2021]["central_virginia"] == 89_337_000  # partial first year
    assert by_year[2021]["additional_local"] == 2_689_000
    for year, billions in ((2023, "3.05"), (2024, "3.18"), (2025, "3.25")):
        value = by_year[year]["general_fund_unrestricted"] / 1_000_000_000
        assert f"{value:.2f}" == billions, year


def test_fiscal_json_in_sync():
    current = (REPO_ROOT / "data" / "fiscal_history.json").read_text(encoding="utf-8")
    assert current == render_fiscal_json(FISCAL)
    payload = decode_payload(json.loads(current))
    assert [y["fiscal_year"] for y in payload["fiscal_years"]] == [
        2021,
        2022,
        2023,
        2024,
        2025,
    ]


def test_locality_distributions_join_and_sum():
    slugs = {row["slug"] for row in ROWS}
    for fiscal in FISCAL:
        items = [
            item
            for item in LOCALITY_DISTRIBUTIONS
            if item["fiscal_year"] == fiscal["fiscal_year"]
        ]
        assert len(items) == 133, fiscal["fiscal_year"]
        assert {item["slug"] for item in items} == slugs
        education = sum(item["education_return"] for item in items)
        assert abs(education - fiscal["education_return_aggregate"]) <= 1
        local = sum(item["local_option"] for item in items)
        assert abs(local - fiscal["local_option"]) <= 1000


def test_locality_distributions_json_matches_csv():
    current = (REPO_ROOT / "data" / "locality_distributions.json").read_text(
        encoding="utf-8"
    )
    assert current == render_locality_json(LOCALITY_DISTRIBUTIONS)
    payload = decode_payload(json.loads(current))
    assert set(payload["localities"]) == set(BY_SLUG)
    csv_by_slug_year = {
        (row["slug"], row["fiscal_year"]): row
        for row in LOCALITY_DISTRIBUTIONS
    }
    # Sample slugs: home county, largest county, small city, tiny county.
    for slug in (
        "spotsylvania-county",
        "fairfax-county",
        "norton-city",
        "highland-county",
    ):
        entry = payload["localities"][slug]
        assert entry["locality"] == BY_SLUG[slug]["locality"]
        assert [year["fiscal_year"] for year in entry["years"]] == [
            2021,
            2022,
            2023,
            2024,
            2025,
        ]
        for year in entry["years"]:
            row = csv_by_slug_year[(slug, year["fiscal_year"])]
            assert year["education_return"] == float(row["education_return"])
            assert year["local_option"] == float(row["local_option"])
    spotsylvania_2025 = payload["localities"]["spotsylvania-county"]["years"][-1]
    assert spotsylvania_2025["education_return"] == 30505220.42
    assert spotsylvania_2025["local_option"] == 30868149.80


DIVISIONS = load_division_rows()
CROSSWALK = load_crosswalk_rows()


def test_school_crosswalk_resolves_all_localities():
    assert len(CROSSWALK) == 133
    assert {row["slug"] for row in CROSSWALK} == set(BY_SLUG)
    codes = {row["division_code"] for row in DIVISIONS}
    assert all(row["division_code"] in codes for row in CROSSWALK)
    # 129 distinct divisions serve the 133 localities; the two town
    # divisions (Colonial Beach, West Point) are in the dataset but
    # not mapped to a county-equivalent.
    assert len({row["division_code"] for row in CROSSWALK}) == 129
    assert len(DIVISIONS) == 131
    for row in CROSSWALK:
        assert row["relationship"] == EXPECTED_RELATIONSHIPS.get(
            row["slug"], "own"
        )


def test_school_spending_sums_and_known_values():
    by_code = {row["division_code"]: row for row in DIVISIONS}
    for row in DIVISIONS:
        if row["total_disbursements"] is None:
            assert row["division_code"] == 66  # Northumberland did not submit
            continue
        spend = sum(row[field] or 0 for field in SPEND_FIELDS)
        assert abs(spend - row["total_disbursements"]) <= 2
    spotsylvania = by_code[88]
    assert spotsylvania["schools"] == 34
    assert round(spotsylvania["adm"]) == 23875
    assert spotsylvania["sales_tax_per_pupil"] == 1442
    assert spotsylvania["total_operations_per_pupil"] == 15867
    assert round(spotsylvania["teachers_fte"]) == 1673
    # Joint divisions: both localities resolve to the fiscal agent.
    xwalk = {row["slug"]: row for row in CROSSWALK}
    assert xwalk["fairfax-city"]["division_code"] == 29
    assert xwalk["emporia-city"]["division_code"] == 40
    assert xwalk["james-city-county"]["division_code"] == 131
    assert xwalk["covington-city"]["division_code"] == 3


def test_school_json_matches_csvs():
    current = (REPO_ROOT / "data" / "school_context.json").read_text(
        encoding="utf-8"
    )
    assert current == render_school_json(DIVISIONS, CROSSWALK)
    payload = decode_payload(json.loads(current))
    assert set(payload["localities"]) == set(BY_SLUG)
    assert payload["fiscal_year"] == 2025
    # Payroll wage tiers ship in the payload so the site and the
    # Python estimator can never drift apart.
    assert payload["payroll_wages"]["bls_oews_vintage"] == BLS_OEWS_VINTAGE
    assert len(payload["payroll_wages"]["roles"]) == len(PAYROLL_ROLES)


def test_payroll_estimate_tiers_and_reconciliation():
    by_code = {row["division_code"]: row for row in DIVISIONS}
    # Northumberland submitted no staffing tables: unavailable.
    assert estimate_payroll(by_code[66]) is None
    for row in DIVISIONS:
        estimate = estimate_payroll(row)
        if row["total_disbursements"] is None:
            assert estimate is None
            continue
        assert estimate is not None
        # Shares reconcile against total disbursements.
        assert abs(
            estimate["priced_share_pct"]
            + estimate["remainder_share_pct"] - 100
        ) < 0.01
        assert 0 < estimate["priced_payroll"] < row["total_disbursements"]
        # Instructional roles are division-tier (Table 19 salaries);
        # only the two trades groups remain statewide BLS proxies.
        # (A role with zero positions in a division is omitted.)
        tiers = [r["tier"] for r in estimate["rows"]]
        assert tiers == sorted(tiers)
        assert tiers.count("statewide") <= 2
        assert tiers.count("division") >= 3
        for priced in estimate["rows"]:
            assert priced["payroll"] == priced["positions"] * priced["avg_pay"]
        # Table 19 cross-checks: split counts sum to the combined
        # principals/AP count already in the dataset.
        assert abs(
            (row["principals_positions"] or 0)
            + (row["assistant_principals_positions"] or 0)
            - row["principals_assistant_principals"]
        ) < 0.01
    spotsylvania = estimate_payroll(by_code[88])
    teaching = spotsylvania["rows"][0]
    # Teaching positions include counselors/librarians (Table 19),
    # so the count exceeds classroom-teacher FTE (Table 17b).
    assert round(teaching["positions"], 2) == 1780.07
    assert round(teaching["avg_pay"]) == 67792
    assert round(teaching["payroll"] / 1e6, 1) == 120.7
    assert round(spotsylvania["teaching_share_of_instruction_pct"]) == 44
    assert round(spotsylvania["priced_share_pct"], 1) == 38.4
    by_label = {r["label"]: r for r in spotsylvania["rows"]}
    assert round(by_label["Principals"]["avg_pay"]) == 139426
    assert round(by_label["Assistant principals"]["avg_pay"]) == 111741
    assert round(by_label["Teacher aides"]["avg_pay"]) == 30651


LOCAL_GOV = load_local_gov_rows()


def test_local_gov_resolves_all_localities():
    assert len(LOCAL_GOV) == 133
    assert {row["slug"] for row in LOCAL_GOV} == set(BY_SLUG)
    for row in LOCAL_GOV:
        assert BY_SLUG[row["slug"]]["locality_code"] == row["locality_code"]
        assert row["fiscal_year"] == 2025
        assert row["source_url"].endswith("/comparative-reports/24854")


def test_local_gov_not_reported_are_blank_never_estimated():
    not_reported = {r["slug"] for r in LOCAL_GOV if r["status"] == "not-reported"}
    assert not_reported == EXPECTED_NOT_REPORTED
    assert len(not_reported) == 10
    for row in LOCAL_GOV:
        if row["status"] == "not-reported":
            assert all(row[field] is None for field in NUMERIC_FIELDS)
        else:
            assert row["status"] == "reported"
            assert row["population"] > 0
    # Norton reported late and IS in the amended report.
    by_slug = {row["slug"]: row for row in LOCAL_GOV}
    assert by_slug["norton-city"]["status"] == "reported"
    assert by_slug["amherst-county"]["status"] == "not-reported"


def test_local_gov_sums_and_known_values():
    for row in LOCAL_GOV:
        if row["status"] != "reported":
            continue
        revenue = sum(row[field] or 0 for field in REVENUE_FIELDS)
        assert abs(revenue - row["revenue_total"]) <= 2, row["locality"]
        mo = sum(row[field] or 0 for field in MO_FIELDS)
        assert abs(mo - row["spend_maintenance_operations"]) <= 2, row["locality"]
        spend = sum(row[field] or 0 for field in LOCAL_GOV_SPEND_FIELDS)
        assert abs(spend - row["spend_total"]) <= 2, row["locality"]
    by_slug = {row["slug"]: row for row in LOCAL_GOV}
    spotsylvania = by_slug["spotsylvania-county"]
    assert spotsylvania["population"] == 149920
    assert spotsylvania["revenue_total"] == 705168576
    assert spotsylvania["spend_education"] == 385980137
    assert spotsylvania["spend_total"] == 777198065
    assert by_slug["fairfax-county"]["spend_total"] == 7195621675 + 660666523 + 587581042
    assert by_slug["highland-county"]["population"] == 2285
    assert by_slug["norton-city"]["spend_education"] == 13801229


def test_local_gov_json_matches_csv():
    current = (REPO_ROOT / "data" / "local_government.json").read_text(
        encoding="utf-8"
    )
    assert current == render_local_gov_json(LOCAL_GOV)
    payload = decode_payload(json.loads(current))
    assert set(payload["localities"]) == set(BY_SLUG)
    assert payload["fiscal_year"] == 2025


TRANSPORTATION = load_transportation_rows()
TRANSPORTATION_TOP = load_top_project_rows()
TRANSPORTATION_EXPENDED = load_expended_top_rows()


def test_transportation_resolves_all_localities():
    assert len(TRANSPORTATION) == 133
    assert {row["slug"] for row in TRANSPORTATION} == set(BY_SLUG)
    for row in TRANSPORTATION:
        assert BY_SLUG[row["slug"]]["locality_code"] == row["locality_code"]
        assert (row["syip_first_year"], row["syip_last_year"]) == (2027, 2032)
        assert row["retrieved_at"] == "2026-12-10"
        assert row["source_url"] == (
            "https://syip.virginiadot.org/Pages/allProjects.aspx"
        )


def test_transportation_universe_accounting():
    # Every retrieved UPC is mapped, canceled, or listed unmapped;
    # district-wide/multi/statewide projects are never dropped
    # silently, and canceled projects never count as programmed.
    unmapped = sum(UNMAPPED_JURISDICTIONS.values())
    assert unmapped == 125
    assert MAPPED_PROJECTS + CANCELED_EXCLUDED + unmapped == (
        RETRIEVED_UNIQUE_UPCS
    )
    assert sum(r["project_count"] for r in TRANSPORTATION) == MAPPED_PROJECTS
    assert sum(r["canceled_excluded_count"] for r in TRANSPORTATION) == (
        CANCELED_EXCLUDED
    )
    assert sum(r["town_project_count"] for r in TRANSPORTATION) == TOWN_PROJECTS
    assert "Richmond District-wide" in UNMAPPED_JURISDICTIONS
    assert "Statewide" in UNMAPPED_JURISDICTIONS
    zero = {r["slug"] for r in TRANSPORTATION if r["project_count"] == 0}
    assert zero == {"franklin-city"}


def test_transportation_jurisdiction_mapping():
    locality_slugs = {row["locality"]: row["slug"] for row in ROWS}
    # Bare independent-city names map to the city, not the county.
    assert slug_for_jurisdiction("Fairfax", locality_slugs) == "fairfax-city"
    assert slug_for_jurisdiction("Richmond", locality_slugs) == "richmond-city"
    assert slug_for_jurisdiction("Roanoke", locality_slugs) == "roanoke-city"
    assert slug_for_jurisdiction("Fairfax County", locality_slugs) == (
        "fairfax-county"
    )
    # Towns map to their containing county-equivalent.
    assert slug_for_jurisdiction("Christiansburg", locality_slugs) == (
        "montgomery-county"
    )
    assert slug_for_jurisdiction("Herndon", locality_slugs) == "fairfax-county"
    assert slug_for_jurisdiction("Leesburg", locality_slugs) == "loudoun-county"
    assert slug_for_jurisdiction("King & Queen County", locality_slugs) == (
        "king-and-queen-county"
    )
    # Unassignable values stay unmapped, listed not dropped.
    for jurisdiction in UNMAPPED_JURISDICTIONS:
        assert slug_for_jurisdiction(jurisdiction, locality_slugs) is None


def test_transportation_sums_and_known_values():
    for row in TRANSPORTATION:
        phases = row["estimate_pe"] + row["estimate_rw"] + row["estimate_cn"]
        assert abs(phases - row["total_estimate"]) <= max(
            row["project_count"], 1
        ), row["locality"]
        assert row["town_project_count"] <= row["project_count"]
    by_slug = {row["slug"]: row for row in TRANSPORTATION}
    spotsylvania = by_slug["spotsylvania-county"]
    assert spotsylvania["project_count"] == 54
    assert spotsylvania["total_estimate"] == 626957280
    assert spotsylvania["total_allocations"] == 647355272
    assert spotsylvania["syip_allocations"] == 136480848
    assert by_slug["fairfax-county"]["project_count"] == 92
    assert by_slug["fairfax-city"]["project_count"] == 23
    assert by_slug["york-county"]["project_count"] == 26
    assert by_slug["highland-county"]["project_count"] == 3
    assert by_slug["norton-city"]["project_count"] == 16
    assert by_slug["norfolk-city"]["syip_allocations"] == 400758447
    assert by_slug["franklin-city"]["total_estimate"] == 0


def test_transportation_top_projects_capped_and_ordered():
    locality_slugs = {row["locality"]: row["slug"] for row in ROWS}
    counts = {row["slug"]: row["project_count"] for row in TRANSPORTATION}
    by_slug = {}
    for item in TRANSPORTATION_TOP:
        by_slug.setdefault(item["slug"], []).append(item)
        assert slug_for_jurisdiction(
            item["jurisdiction_desc"], locality_slugs
        ) == item["slug"]
        assert item["status"] != "Canceled"
    assert len({item["upc"] for item in TRANSPORTATION_TOP}) == len(
        TRANSPORTATION_TOP
    )
    for slug, items in by_slug.items():
        assert len(items) == min(TOP_PROJECTS_PER_LOCALITY, counts[slug])
        assert [i["rank"] for i in items] == list(range(1, len(items) + 1))
        estimates = [i["estimate"] for i in items]
        assert estimates == sorted(estimates, reverse=True)
    spot_top = by_slug["spotsylvania-county"]
    assert spot_top[0]["upc"] == 123909
    assert spot_top[0]["estimate"] == 68659081
    assert "franklin-city" not in by_slug


def test_transportation_json_matches_csvs():
    current = (REPO_ROOT / "data" / "transportation_projects.json").read_text(
        encoding="utf-8"
    )
    assert current == render_transportation_json(
        TRANSPORTATION, TRANSPORTATION_TOP
    )
    payload = decode_payload(json.loads(current))
    assert set(payload["localities"]) == set(BY_SLUG)
    assert (payload["syip_first_year"], payload["syip_last_year"]) == (
        2027,
        2032,
    )
    assert payload["mapped_projects"] == MAPPED_PROJECTS
    assert payload["unmapped_jurisdictions"] == UNMAPPED_JURISDICTIONS
    assert len(payload["localities"]["spotsylvania-county"]["top_projects"]) == 8


def test_transportation_expended_snapshot():
    # Narrow expended-to-date layer: top eight by TOTAL_EXPEND per
    # locality, same-row PE/RW/CN expended/estimate/allocations,
    # locality cumulative mapped, date-stamped living snapshot.
    assert EXPENDED_RETRIEVED_AT == "2026-12-11"
    assert len(TRANSPORTATION_EXPENDED) == EXPENDED_TOP_ROWS == 929
    assert sum(i["expenditures"] for i in TRANSPORTATION_EXPENDED) == (
        EXPENDED_TOP_TOTAL
    )
    assert sum(r["total_expenditures"] for r in TRANSPORTATION) == (
        MAPPED_EXPENDED_TOTAL
    ) == 10011007639
    assert UNMAPPED_EXPENDED_TOTAL == 3075008037
    # GA coded actuals deliberately not built (69.9% uncoded).
    assert GA_CODED_ACTUALS_UNCODED_PERCENT == 69.9
    locality_slugs = {row["locality"]: row["slug"] for row in ROWS}
    counts = {row["slug"]: row["project_count"] for row in TRANSPORTATION}
    by_slug = {}
    for item in TRANSPORTATION_EXPENDED:
        by_slug.setdefault(item["slug"], []).append(item)
        assert slug_for_jurisdiction(
            item["jurisdiction_desc"], locality_slugs
        ) == item["slug"]
        assert item["status"] != "Canceled"
        for phases, total in (
            (("expenditures_pe", "expenditures_rw", "expenditures_cn"),
             "expenditures"),
            (("estimate_pe", "estimate_rw", "estimate_cn"), "estimate"),
        ):
            values = [item[field] for field in phases]
            if all(v is not None for v in values):
                assert abs(sum(values) - item[total]) <= 2
            else:
                assert item[total] == 0
    assert len({i["upc"] for i in TRANSPORTATION_EXPENDED}) == 929
    for slug, items in by_slug.items():
        assert len(items) == min(TOP_PROJECTS_PER_LOCALITY, counts[slug])
        amounts = [i["expenditures"] for i in items]
        assert amounts == sorted(amounts, reverse=True)
    assert "franklin-city" not in by_slug
    # Anomalies pinned, not cleaned: over-estimate rows and blank
    # allocations (blank is None, never zero).
    assert sum(
        1 for i in TRANSPORTATION_EXPENDED
        if i["expenditures"] > i["estimate"]
    ) == 68
    assert sum(
        1 for i in TRANSPORTATION_EXPENDED if i["allocations"] is None
    ) == 35
    assert sum(
        1 for i in TRANSPORTATION_EXPENDED
        if i["status"] == "Construction Completed"
    ) == 199
    spot = by_slug["spotsylvania-county"]
    assert spot[0]["upc"] == 105464
    assert spot[0]["expenditures"] == 23782290
    assert round(100 * spot[0]["expenditures"] / spot[0]["estimate"], 1) == 92.5
    # Over-100% rows stay as published.
    assert round(100 * spot[3]["expenditures"] / spot[3]["estimate"], 1) == 101.9


def test_transportation_expended_json_matches_csvs():
    current = (REPO_ROOT / "data" / "transportation_expended.json").read_text(
        encoding="utf-8"
    )
    assert current == render_expended_json(
        TRANSPORTATION, TRANSPORTATION_EXPENDED
    )
    payload = decode_payload(json.loads(current))
    assert set(payload["localities"]) == set(BY_SLUG)
    assert payload["retrieved_at"] == "2026-12-11"
    assert payload["service_last_edit_utc"] == "2026-10-14T19:21:39Z"
    assert payload["mapped_expended_total"] == MAPPED_EXPENDED_TOTAL
    assert payload["unmapped_expended_total"] == UNMAPPED_EXPENDED_TOTAL
    assert payload["anomalies"]["expended_over_estimate_mapped"] == 177
    assert payload["anomalies"]["allocations_blank_mapped"] == 106
    spot = payload["localities"]["spotsylvania-county"]
    assert spot["cumulative_expended"] == 159349078
    assert spot["project_count"] == 54
    assert len(spot["expended_top_projects"]) == 8
    assert spot["top_expended_total"] == sum(
        p["expenditures"] for p in spot["expended_top_projects"]
    )
    franklin = payload["localities"]["franklin-city"]
    assert franklin["cumulative_expended"] == 0
    assert franklin["expended_top_projects"] == []


def test_detail_summary_json_matches_csvs():
    current = (REPO_ROOT / "data" / "detail_summary.json").read_text(
        encoding="utf-8"
    )
    rendered = render_detail_summary_json(
        load_locality_rows(),
        load_division_rows(),
        load_crosswalk_rows(),
        load_local_gov_rows(),
        load_transportation_rows(),
        load_taxable_sales_rows(),
        load_school_capital_rows(),
    )
    assert current == rendered
    payload = decode_payload(json.loads(current))
    assert len(payload["localities"]) == 133
    spotsylvania = payload["localities"]["spotsylvania-county"]
    assert spotsylvania["received"][0] == 2025
    # Compare-table fields: multi-year received total + year count,
    # per-pupil school figures.
    assert spotsylvania["received"][4] == 5
    assert spotsylvania["received"][3] > spotsylvania["received"][1]
    assert spotsylvania["schools"][3] == 1442
    assert spotsylvania["schools"][4] == 15867
    assert spotsylvania["schools"][0] == 34
    assert spotsylvania["transportation"][0] == 54
    # Taxable-sales counter: CY2025, rank 14, per-resident present;
    # a not-reported locality keeps per-resident null.
    assert spotsylvania["taxable_sales"][0] == 2025
    assert spotsylvania["taxable_sales"][2] == 14
    assert round(spotsylvania["taxable_sales"][3]) == 16280
    assert payload["localities"]["warren-county"]["taxable_sales"][3] is None
    # School-capital compare fields: APA total/per-pupil present for
    # a reported own-division locality, null (never zero) where not
    # reported, cumulative only for the eight levying localities.
    capital = spotsylvania["school_capital"]
    assert capital[0] > 0 and capital[1] > 0 and capital[2] is None
    warren = payload["localities"]["warren-county"]["school_capital"]
    assert warren[0] is None and warren[1] is None
    danville = payload["localities"]["danville-city"]["school_capital"]
    assert danville[2] == 30_739_149
    # Compact by design: an order of magnitude under the full layers.
    assert len(current.encode()) < 60_000


TAXABLE = load_taxable_sales_rows()
TAXABLE_CATEGORIES = load_top_category_rows()


def test_taxable_sales_resolves_all_localities():
    for year in (2022, 2023, 2024, 2025):
        rows = [r for r in TAXABLE if r["calendar_year"] == year]
        assert len(rows) == 133
        assert {r["slug"] for r in rows} == set(BY_SLUG)
        ranked = sorted(rows, key=lambda r: -r["taxable_sales"])
        assert [r["rank"] for r in ranked] == list(range(1, 134))
        total = sum(r["taxable_sales"] for r in rows)
        assert 0 <= TAXABLE_STATE_TOTALS[year] - total < TAXABLE_STATE_TOTALS[year] * 0.001


def test_taxable_sales_known_values():
    spotsylvania = {
        r["calendar_year"]: r
        for r in TAXABLE if r["slug"] == "spotsylvania-county"
    }
    assert spotsylvania[2025]["taxable_sales"] == 2440750061.48
    assert spotsylvania[2025]["rank"] == 14
    assert spotsylvania[2025]["dealers"] == 2017
    assert spotsylvania[2022]["taxable_sales"] == 2377400013.22
    top = [
        r for r in TAXABLE_CATEGORIES
        if r["slug"] == "spotsylvania-county"
    ]
    assert len(top) == 8
    assert top[0]["category"] == "General Merchandise Stores"
    assert top[0]["amount"] == 413043854.00
    assert sum(r["amount"] for r in top) <= spotsylvania[2025]["taxable_sales"]


def test_taxable_sales_json_matches_csvs():
    current = (REPO_ROOT / "data" / "taxable_sales.json").read_text(
        encoding="utf-8"
    )
    assert current == render_taxable_sales_json(TAXABLE, TAXABLE_CATEGORIES)
    payload = decode_payload(json.loads(current))
    assert set(payload["localities"]) == set(BY_SLUG)
    assert (payload["first_year"], payload["latest_year"]) == (2022, 2025)
    entry = payload["localities"]["spotsylvania-county"]
    assert len(entry["years"]) == 4
    assert len(entry["top_categories"]) == 8
    # Honesty caveat travels with the payload.
    assert "do not" in payload["description"]
    assert "multiply out" in payload["description"]


def test_web_format_round_trip():
    # Columnar encoding must be lossless (values exact at 2dp):
    # keyed localities, dotted division columns, nested year tables,
    # string dictionaries, nulls, and plain metadata (payroll_wages
    # shape must survive untouched -- the dialog reads roles as a list).
    payload = {
        "description": "synthetic",
        "payroll_wages": {"roles": [{"role": "aides", "wage": 40960}]},
        "localities": {
            f"slug-{i}": {
                "locality": f"Place {i}",
                "region": "general" if i % 2 else "hampton-roads",
                "note": None if i % 3 else "shared note text here",
                "division": {"adm": 100.01 + i, "schools": i},
                "years": [{"year": 2024, "amount": 1.01},
                          {"year": 2025, "amount": 2.5}],
            }
            for i in range(12)
        },
    }
    encoded = encode_payload(payload)
    table = encoded["localities"]
    assert table["columns"][0] == "slug"
    assert "division.adm" in table["columns"]
    assert table["dict"]  # repeated region/note strings dictionary-coded
    decoded = decode_payload(encoded)
    assert decoded["payroll_wages"] == payload["payroll_wages"]
    assert set(decoded["localities"]) == set(payload["localities"])
    entry = decoded["localities"]["slug-4"]
    assert entry["region"] == "hampton-roads"
    assert entry["division"] == {"adm": 104.01, "schools": 4}
    assert entry["years"][1] == {"year": 2025, "amount": 2.5}
    assert "slug" not in entry  # inserted key dropped on decode


def test_generated_web_json_minified_columnar():
    # Every generated website JSON is one minified line with a
    # columnar table; canonical CSV/GeoJSON stay human-readable.
    for name in (
        "rates.json", "detail_summary.json", "fiscal_history.json",
        "locality_distributions.json", "local_government.json",
        "school_context.json", "taxable_sales.json",
        "transportation_projects.json", "map_paths.json",
        "general_fund.json", "school_capital.json",
        "regional_authorities.json", "referenda_2026.json",
        "meals_lodging.json",
    ):
        text = (REPO_ROOT / "data" / name).read_text(encoding="utf-8")
        assert text.count("\n") == 1 and text.endswith("\n"), name
        payload = json.loads(text)
        table = (
            payload.get("localities") or payload.get("fiscal_years")
            or payload.get("functions") or payload.get("authorities")
            or payload
        )
        assert isinstance(table["columns"], list), name
        assert isinstance(table["rows"], list), name


def test_map_paths_in_sync_with_geojson():
    # Precomputed paths regenerate exactly from the canonical
    # GeoJSON + rates slugs; drift fails here and in validate_data.
    current = (REPO_ROOT / "data" / "map_paths.json").read_text(encoding="utf-8")
    rendered = render_map_paths_json(
        {row["fips"]: row["slug"] for row in ROWS}
    )
    assert current == rendered
    payload = json.loads(current)
    assert payload["view_box"] == [960, 510]
    assert payload["columns"] == ["slug", "d", "bbox"]
    assert len(payload["rows"]) == 133
    assert {row[0] for row in payload["rows"]} == set(BY_SLUG)
    for slug, d, bbox in payload["rows"]:
        assert d.startswith("M") and d.endswith("Z"), slug
        min_x, min_y, max_x, max_y = bbox
        assert 0 <= min_x < max_x <= 960, slug
        assert 0 <= min_y < max_y <= 510, slug


GENERAL_FUND = load_general_fund_rows()


def test_general_fund_sums_shares_and_slice():
    functions = [r for r in GENERAL_FUND if r["level"] == "function"]
    service = [r for r in GENERAL_FUND if r["level"] == "service_area"]
    context = {
        r["service_area"]: r["amount"]
        for r in GENERAL_FUND if r["level"] == "context"
    }
    # Audited functions sum exactly to the ACFR total; preliminary
    # cash service areas sum exactly to the RD451 total. The two
    # denominators stay separate (basis difference about 0.2%).
    assert len(functions) == 8
    assert sum(r["amount"] for r in functions) == AUDITED_TOTAL
    assert AUDITED_TOTAL == 34_099_267_000
    assert len(service) == 41
    assert sum(r["amount"] for r in service) == CASH_TOTAL
    assert CASH_TOTAL == 34_025_179_000
    assert AUDITED_TOTAL - CASH_TOTAL == 74_088_000
    by_function = {r["function"]: r["amount"] for r in functions}
    assert round(100 * by_function["Education"] / AUDITED_TOTAL, 1) == 43.7
    assert round(
        100 * by_function["Individual and Family Services"] / AUDITED_TOTAL, 1
    ) == 31.1
    assert by_function["Debt Service"] == 27_430_000 + 6_014_000
    # Service-area spot checks against RD451 p. 12.
    areas = {(r["function"], r["service_area"]): r["amount"] for r in service}
    assert areas[("Education", "Grades K-12")] == 10_824_638_000
    assert areas[("Education", "Higher Education")] == 3_895_033_000
    assert areas[
        ("Individual and Family Services", "Medical Assistance Services")
    ] == 7_691_622_000
    assert areas[("Administration of Justice", "Corrections")] == 2_001_575_000
    assert areas[
        ("Individual and Family Services",
         "Behavioral Health and Developmental Services")
    ] == 1_454_783_000
    assert areas[("General Government", "Car Tax Relief (PPTRA)")] == 949_797_000
    # Slice matches fiscal_history.csv and is about 9.5% of audited
    # expenditures; pro-rata spreads sum back to the slice.
    fiscal_latest = load_fiscal_rows()[-1]
    assert SALES_TAX_SLICE == float(fiscal_latest["general_fund_unrestricted"])
    assert context[
        "Sales-tax General Fund slice (2.025% unrestricted)"
    ] == SALES_TAX_SLICE
    assert round(100 * SALES_TAX_SLICE / AUDITED_TOTAL, 1) == 9.5
    pro_rata = sum(
        SALES_TAX_SLICE * r["amount"] / AUDITED_TOTAL for r in functions
    )
    assert abs(pro_rata - SALES_TAX_SLICE) < 0.01
    pro_rata_service = sum(
        SALES_TAX_SLICE * r["amount"] / CASH_TOTAL for r in service
    )
    assert abs(pro_rata_service - SALES_TAX_SLICE) < 0.01
    # Caveat context: income tax dominates; rebate committed for
    # next-year issue, never an expenditure denominator input.
    assert context["Individual and fiduciary income tax"] == 21_892_442_000
    assert context[
        "Individual income tax rebate (committed, issued FY2026)"
    ] == 977_843_000
    assert context["Distributions to localities"] == 16_617_000_000


def test_general_fund_json_matches_csv():
    current = (REPO_ROOT / "data" / "general_fund.json").read_text(
        encoding="utf-8"
    )
    assert current == render_general_fund_json(GENERAL_FUND)
    payload = decode_payload(json.loads(current))
    assert payload["fiscal_year"] == 2025
    assert payload["audited_total"] == AUDITED_TOTAL
    assert payload["cash_total"] == CASH_TOTAL
    assert len(payload["functions"]) == 8
    assert len(payload["service_areas"]) == 41
    assert "pooled" in payload["description"]
    assert "illustrative" in payload["description"]


SCHOOL_CAPITAL = load_school_capital_rows()
CAPITAL_BY_SLUG = {row["slug"]: row for row in SCHOOL_CAPITAL}


def test_school_capital_apa_and_vdoe_universes():
    assert len(SCHOOL_CAPITAL) == 133
    assert {row["slug"] for row in SCHOOL_CAPITAL} == set(BY_SLUG)
    reported = [r for r in SCHOOL_CAPITAL if r["apa_status"] == "reported"]
    not_reported = [r for r in SCHOOL_CAPITAL if r["apa_status"] != "reported"]
    assert len(reported) == 123 and len(not_reported) == 10
    # Not reported stays blank, never zero-filled.
    for row in not_reported:
        assert row["apa_education_capital"] is None
        assert row["apa_education_debt_service"] is None
        assert apa_total(row) is None and apa_per_pupil(row) is None
    assert sum(r["apa_education_capital"] for r in reported) == float(
        APA_EDUCATION_CAPITAL_TOTAL
    )
    assert sum(r["apa_education_debt_service"] for r in reported) == float(
        APA_EDUCATION_DEBT_TOTAL
    )
    # VDOE totals count each division once (130 of 131 reported;
    # Northumberland blank), not once per locality.
    # Locality rows map to 129 divisions (4 joint pairs); the two
    # town divisions (Colonial Beach, West Point) are in the VDOE
    # statewide totals but serve no county-equivalent row.
    mapped = {r["division_code"] for r in SCHOOL_CAPITAL}
    assert len(mapped) == 129
    divisions = load_division_rows()
    vdoe = [r for r in divisions if r["spend_facilities"] is not None]
    assert len(divisions) == 131 and len(vdoe) == 130
    assert round(sum(r["spend_facilities"] for r in vdoe), 2) == (
        VDOE_FACILITIES_TOTAL
    )
    assert round(sum(r["spend_debt_service"] for r in vdoe), 2) == VDOE_DEBT_TOTAL
    # 46 zero-debt divisions: locality pays the debt directly.
    assert sum(1 for r in vdoe if r["spend_debt_service"] == 0) == (
        VDOE_ZERO_DEBT_DIVISIONS
    )
    northumberland = CAPITAL_BY_SLUG["northumberland-county"]
    assert northumberland["vdoe_facilities"] is None
    assert northumberland["vdoe_debt_service"] is None


def test_school_capital_per_pupil_own_division_only():
    danville = CAPITAL_BY_SLUG["danville-city"]
    assert apa_total(danville) == 88_042_636 + 10_974_517
    assert apa_per_pupil(danville) == round(
        apa_total(danville) / danville["adm"], 2
    )
    # Shared divisions: no per-pupil figure from one locality's
    # dollars over both localities' ADM.
    for slug in ("fairfax-city", "fairfax-county", "williamsburg-city",
                 "james-city-county", "covington-city"):
        assert apa_per_pupil(CAPITAL_BY_SLUG[slug]) is None, slug


def test_additional_tax_profiles():
    profiles = [
        r for r in SCHOOL_CAPITAL
        if r["cumulative_through_fy2025"] is not None
    ]
    assert {r["slug"] for r in profiles} == set(ADDITIONAL_LOCALITIES)
    assert sum(r["cumulative_through_fy2025"] for r in profiles) == float(
        ADDITIONAL_CUMULATIVE_TOTAL
    )
    expected = {
        "danville-city": 30_739_149,
        "henry-county": 22_212_783,
        "gloucester-county": 22_183_901,
        "halifax-county": 20_857_413,
        "northampton-county": 7_888_115,
        "pittsylvania-county": 6_753_163,
        "patrick-county": 5_926_293,
        "charlotte-county": 3_125_311,
    }
    for slug, amount in expected.items():
        assert CAPITAL_BY_SLUG[slug]["cumulative_through_fy2025"] == amount
        assert BY_SLUG[slug]["region"] == "additional-local"
    # Historic Triangle additional rate is a different tax: no profile.
    for slug in ("james-city-county", "williamsburg-city", "york-county",
                 "mecklenburg-county"):
        assert CAPITAL_BY_SLUG[slug]["cumulative_through_fy2025"] is None
    # Exact FY2025 collections: Pittsylvania only (county dashboard);
    # the other seven are not open data and stay blank.
    fy2025 = [r for r in SCHOOL_CAPITAL if r["fy2025_collections"] is not None]
    assert [r["slug"] for r in fy2025] == ["pittsylvania-county"]
    assert fy2025[0]["fy2025_collections"] == PITTSYLVANIA_FY2025_COLLECTIONS
    # Referendum/expiry conflicts resolved and labeled by basis.
    charlotte = CAPITAL_BY_SLUG["charlotte-county"]
    assert charlotte["referendum_expiry"] == "2040-06-30"
    assert "ordinance as amended" in charlotte["expiry_basis"]
    assert "2050" in charlotte["notes"]
    pittsylvania = CAPITAL_BY_SLUG["pittsylvania-county"]
    assert pittsylvania["referendum_date"] == "2022-11-08"
    assert pittsylvania["referendum_expiry"] == "2042-02-15"
    assert "2021" in pittsylvania["notes"] and "failed" in pittsylvania["notes"]
    halifax = CAPITAL_BY_SLUG["halifax-county"]
    assert halifax["apa_status"] == "not-reported"
    assert halifax["cumulative_through_fy2025"] == 20_857_413


def test_school_capital_json_matches_csv():
    current = (REPO_ROOT / "data" / "school_capital.json").read_text(
        encoding="utf-8"
    )
    assert current == render_school_capital_json(SCHOOL_CAPITAL)
    payload = decode_payload(json.loads(current))
    assert payload["fiscal_year"] == 2025
    assert len(payload["localities"]) == 133
    statewide = payload["statewide"]
    assert statewide["apa_education_capital"] == APA_EDUCATION_CAPITAL_TOTAL
    assert statewide["additional_cumulative_through_fy2025"] == (
        ADDITIONAL_CUMULATIVE_TOTAL
    )
    assert "never summed" in payload["description"]
    assert payload["localities"]["danville-city"]["apa_per_pupil"] > 0
    assert payload["localities"]["fairfax-city"]["apa_per_pupil"] is None
    assert payload["localities"]["halifax-county"]["apa_total"] is None


AUTHORITIES = load_authority_rows()
AUTHORITY_MEMBERS = load_member_rows()
AUTHORITY_PROJECTS = load_project_rows()


def test_regional_authorities_universe_and_splits():
    by_id = {r["authority_id"]: r for r in AUTHORITIES}
    assert list(by_id) == ["hrtac", "nvta", "cvta", "historic-triangle"]
    assert MEMBER_MAP_LOCALITIES == {
        "hrtac": 14, "nvta": 9, "cvta": 8, "historic-triangle": 3}
    slugs = [m["slug"] for m in AUTHORITY_MEMBERS if m["slug"]]
    assert len(set(slugs)) == DISTINCT_MAP_LOCALITIES == 31
    assert len(AUTHORITY_MEMBERS) == 35  # + Town of Ashland row
    # Historic Triangle localities are HRTAC members too.
    for slug in ("james-city-county", "williamsburg-city", "york-county"):
        ids = [m["authority_id"] for m in AUTHORITY_MEMBERS
               if m["slug"] == slug]
        assert ids == ["hrtac", "historic-triangle"], slug
    # Sales headlines match fiscal_history FY2025 components.
    fiscal = {r["fiscal_year"]: r for r in load_fiscal_rows()}[2025]
    assert SALES_TAX_VIRGINIA_TAX["hrtac"] == fiscal["hampton_roads"]
    assert SALES_TAX_VIRGINIA_TAX["nvta"] == fiscal["northern_virginia"]
    assert SALES_TAX_VIRGINIA_TAX["cvta"] == fiscal["central_virginia"]
    assert SALES_TAX_VIRGINIA_TAX["historic-triangle"] == (
        fiscal["historic_triangle"])
    for aid, row in by_id.items():
        assert row["fy2025_sales_tax_virginia_tax"] == (
            SALES_TAX_VIRGINIA_TAX[aid])
        sales = row["fy2025_sales_tax_authority"] or (
            row["fy2025_sales_tax_virginia_tax"])
        assert abs(sales + row["fy2025_other_revenue"]
                   - row["fy2025_total_revenue"]) <= 1, aid
    assert by_id["hrtac"]["fy2025_program_expenditure"] == 499_684_584
    assert by_id["cvta"]["fy2025_distributions"] == 114_353_000
    assert by_id["cvta"]["carry_forward"] == 341_900_000
    assert "34.306" in by_id["cvta"]["fy2025_detail"]
    assert by_id["historic-triangle"]["fy2025_total_revenue"] == 17_144_983
    assert by_id["historic-triangle"][
        "fy2025_program_expenditure"] == 11_124_956


def test_regional_distributions_only_where_sourced():
    nvta = [m for m in AUTHORITY_MEMBERS if m["authority_id"] == "nvta"]
    assert sum(m["fy2025_distribution"] for m in nvta) == (
        NVTA_DISTRIBUTIONS_TOTAL)
    amounts = [m["fy2025_distribution"] for m in nvta]
    assert (min(amounts), max(amounts)) == NVTA_DISTRIBUTION_RANGE
    by_slug = {m["slug"]: m for m in nvta}
    assert by_slug["fairfax-county"]["fy2025_distribution"] == 54_775_929
    assert by_slug["manassas-park-city"]["fy2025_distribution"] == 659_588
    # CVTA per-locality not in audit; HT locality half unpublished;
    # HRTAC has no redistribution: all blank, never estimated.
    for aid in ("cvta", "historic-triangle", "hrtac"):
        rows = [m for m in AUTHORITY_MEMBERS if m["authority_id"] == aid]
        assert all(m["fy2025_distribution"] is None for m in rows), aid
    ashland = [m for m in AUTHORITY_MEMBERS
               if m["locality"] == "Town of Ashland"]
    assert len(ashland) == 1 and ashland[0]["slug"] == ""


def test_regional_projects_and_json_sync():
    assert len(AUTHORITY_PROJECTS) == 10
    for project in AUTHORITY_PROJECTS:
        assert project["authority_amount"] > 0
        if project["total_cost"] is not None:
            assert project["authority_amount"] <= project["total_cost"]
    hrbt = AUTHORITY_PROJECTS[0]
    assert hrbt["upc"] == "115008" and hrbt["total_cost"] is None
    current = (REPO_ROOT / "data" / "regional_authorities.json").read_text(
        encoding="utf-8")
    assert current == render_authorities_json(
        AUTHORITIES, AUTHORITY_MEMBERS, AUTHORITY_PROJECTS)
    payload = decode_payload(json.loads(current))
    assert payload["fiscal_year"] == 2025
    assert len(payload["authorities"]) == 4
    assert "do not add" in payload["description"]
    assert payload["slug_authorities"]["york-county"] == [
        "hrtac", "historic-triangle"]
    assert "spotsylvania-county" not in payload["slug_authorities"]


REFERENDA = load_referenda_rows()


def test_referenda_universe_and_certified_results():
    voted = [r for r in REFERENDA if r["election_date"] == "2026-11-03"]
    assert len(REFERENDA) == 48 and len(voted) == 47
    assert Counter(r["locality_type"] for r in voted) == {
        "county": 32, "city": 15}
    assert Counter(r["result"] for r in REFERENDA) == {
        "passed": 15, "failed": 32, "scheduled": 1}
    by_slug = {r["slug"]: r for r in REFERENDA}
    # Certified yes % spot checks across the range.
    expected = {
        "charlottesville-city": 72.11, "lexington-city": 69.55,
        "richmond-city": 68.32, "radford-city": 65.56,
        "waynesboro-city": 63.32, "buena-vista-city": 61.64,
        "staunton-city": 57.25, "winchester-city": 56.36,
        "fairfax-city": 55.92, "prince-edward-county": 54.91,
        "albemarle-county": 53.93, "rappahannock-county": 53.38,
        "middlesex-county": 51.09, "chesterfield-county": 50.73,
        "martinsville-city": 50.12, "stafford-county": 49.79,
        "smyth-county": 28.28,
    }
    for slug, pct in expected.items():
        assert by_slug[slug]["yes_percent"] == pct, slug
    martinsville = by_slug["martinsville-city"]
    assert martinsville["yes_votes"] - martinsville["no_votes"] == 10
    # Purpose: Fairfax City PD8 only.
    assert "transportation" in by_slug["fairfax-city"]["purpose"]
    assert all(
        r["purpose"] == "school capital only"
        for r in voted if r["slug"] != "fairfax-city")
    washington = by_slug["washington-county"]
    assert washington["election_date"] == "2027-04-06"
    assert washington["result"] == "scheduled"
    assert washington["yes_votes"] is None


def test_referenda_ordinance_status_and_none_collecting():
    assert Counter(r["ordinance_status"] for r in REFERENDA) == (
        ORDINANCE_COUNTS)
    assert ORDINANCE_COUNTS == {
        "adopted": 5, "advanced": 2, "hearing_scheduled": 3,
        "unknown": 5, "not_applicable": 32, "scheduled_election": 1}
    map_counts = Counter(r["map_status"] for r in REFERENDA)
    map_counts["none"] = 133 - len(REFERENDA)
    assert dict(map_counts) == MAP_STATUS_COUNTS
    assert MAP_STATUS_COUNTS["none"] == 85
    # Authorized is not adopted is not collecting.
    assert all(r["collecting"] == "no" for r in REFERENDA)
    by_slug = {r["slug"]: r for r in REFERENDA}
    adopted = {s for s, r in by_slug.items()
               if r["ordinance_status"] == "adopted"}
    assert adopted == {
        "waynesboro-city", "fairfax-city", "winchester-city",
        "prince-edward-county", "albemarle-county"}
    assert by_slug["waynesboro-city"]["ordinance_date"] == "2026-11-23"
    assert "Jul 1, 2027" in by_slug["fairfax-city"]["effective_claim"]
    assert "unresolved" in by_slug["winchester-city"]["effective_claim"]
    assert "unresolved" in by_slug["albemarle-county"]["effective_claim"]
    hearings = {s: r["next_step_date"] for s, r in by_slug.items()
                if r["ordinance_status"] == "hearing_scheduled"}
    assert hearings == {
        "radford-city": "2026-12-14",
        "chesterfield-county": "2026-12-16",
        "rappahannock-county": "2027-01-04"}


def test_referenda_json_sync_and_description():
    current = (REPO_ROOT / "data" / "referenda_2026.json").read_text(
        encoding="utf-8")
    assert current == render_referenda_json(REFERENDA)
    payload = decode_payload(json.loads(current))
    assert payload["as_of"] == "2026-12-11"
    assert payload["certified_at"] == "2026-12-07"
    assert len(payload["localities"]) == 48
    assert "not adopted is not collecting" in payload["description"]
    assert payload["counts"]["passed"] == 15
    assert payload["counts"]["map_none"] == 85


MEALS_LODGING = load_meals_lodging_rows()


def test_meals_lodging_universe_and_blank_never_zero():
    assert len(MEALS_LODGING) == 133
    reported = [r for r in MEALS_LODGING if r["meals_reported"] == "yes"]
    assert len(reported) == 82
    assert len(MEALS_LODGING) - len(reported) == 51
    for row in MEALS_LODGING:
        # Blank means not reported, never zero; explicit 0 is reported.
        assert (row["meals_rate"] is None) == (row["meals_reported"] == "no")
        assert row["tot_reported"] == "yes"
        assert row["tot_chart_rate"] is not None
    assert sum(r["meals_rate"] == 0 for r in MEALS_LODGING) == 10
    assert sum(r["tot_chart_rate"] == 0 for r in MEALS_LODGING) == 9
    assert (min(r["meals_rate"] for r in reported),
            max(r["meals_rate"] for r in reported)) == (0, 10)
    assert (min(r["tot_chart_rate"] for r in MEALS_LODGING),
            max(r["tot_chart_rate"] for r in MEALS_LODGING)) == (0, 15)
    # County meals cap 6% (58.1-3833); cities may exceed it.
    assert all(r["meals_rate"] <= 6 for r in reported
               if r["locality_type"] == "county")
    assert any(r["meals_rate"] > 6 for r in reported
               if r["locality_type"] == "city")


def test_meals_lodging_regional_split_and_examples():
    assert Counter(r["tot_regional_rate"] for r in MEALS_LODGING) == {
        3: 9, 1: 6, 0: 118}
    by_slug = {r["slug"]: r for r in MEALS_LODGING}
    # Hampton Roads regional TOT is six district cities only --
    # not the 11 sales-region or 14 HRTAC localities.
    assert {s for s, r in by_slug.items()
            if r["tot_regional_rate"] == 1} == {
        "chesapeake-city", "hampton-city", "newport-news-city",
        "norfolk-city", "portsmouth-city", "virginia-beach-city"}
    assert by_slug["york-county"]["tot_regional_rate"] == 0
    # Worked examples: additive stacking, flat bed tax separate.
    spotsy = by_slug["spotsylvania-county"]
    assert (spotsy["meals_rate"], spotsy["tot_local_rate"]) == (6, 11)
    assert spotsy["effective_meal_rate"] == 11.3
    assert round(50 * (1 + spotsy["effective_meal_rate"] / 100), 2) == 55.65
    assert spotsy["effective_lodging_rate"] == 16.3
    assert round(150 * (1 + spotsy["effective_lodging_rate"] / 100), 2) == 174.45
    fairfax = by_slug["fairfax-county"]
    assert (fairfax["meals_rate"], fairfax["tot_local_rate"],
            fairfax["tot_regional_rate"]) == (4, 6, 3)
    assert fairfax["meals_effective_from"] == "2026-01-01"
    assert "Clifton" in fairfax["notes"]
    york = by_slug["york-county"]
    assert (york["meals_rate"], york["tot_local_rate"],
            york["bed_flat_per_night"]) == (6, 5, 2)
    assert york["effective_meal_rate"] == 13
    assert round(50 * (1 + york["effective_meal_rate"] / 100), 2) == 56.50
    assert york["effective_lodging_rate"] == 12
    assert round(150 * (1 + york["effective_lodging_rate"] / 100)
                 + york["bed_flat_per_night"], 2) == 170.00
    # Unverified split stays blank; conditional rows stay out.
    assert by_slug["manassas-park-city"]["tot_local_rate"] is None
    assert by_slug["manassas-park-city"]["effective_lodging_rate"] is None
    assert "40+ rooms" in by_slug["richmond-city"]["conditional_note"]
    assert "Sandbridge" in by_slug["virginia-beach-city"]["conditional_note"]
    assert by_slug["james-city-county"]["bed_flat_per_night"] == 2


def test_meals_lodging_json_sync_and_description():
    current = (REPO_ROOT / "data" / "meals_lodging.json").read_text(
        encoding="utf-8")
    assert current == render_meals_lodging_json(MEALS_LODGING)
    payload = decode_payload(json.loads(current))
    assert payload["as_of"] == "2026-12-11"
    assert len(payload["localities"]) == 133
    assert payload["counts"]["meals_reported"] == 82
    assert payload["counts"]["meals_not_reported"] == 51
    assert "never zero" in payload["description"]
    assert "never folded" in payload["description"]
