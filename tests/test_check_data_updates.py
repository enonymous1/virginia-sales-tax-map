"""Data-refresh watcher: synthetic fixtures, comparison, exit codes.

Fixtures are small invented page/metadata snippets with known values
— no scraped source copies are committed.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

from check_data_updates import (  # noqa: E402
    EXIT_CHANGE,
    EXIT_FETCH_FAILURE,
    EXIT_OK,
    EXIT_PARSE_FAILURE,
    RUNBOOKS,
    FetchError,
    ParseError,
    load_metadata,
    main,
    parse_apa,
    parse_syip,
    parse_taxable_sales,
    parse_vdoe,
    probe_next_year,
    run_checks,
)

METADATA = load_metadata()

VDOE_CURRENT = """
<h2>2024-2025</h2>
<ul><li>Table 1: Membership (XLSX)</li>
<li>Table 12: Receipts by Division (XLSX)</li>
<li>Table 13: Disbursements by Division (XLSX)</li>
<li>Table 15: Sources of Financial Support (XLSM)</li></ul>
<h2>2023-2024</h2>
<ul><li>Table 13: Disbursements by Division (XLSX)</li></ul>
"""

VDOE_NEWER = """
<h2>2025-2026</h2>
<ul><li>Table 1: Membership (XLSX)</li>
<li>Table 12: Receipts by Division (XLSX)</li>
<li>Table 13: Disbursements by Division (XLSX)</li>
<li>Table 15: Sources of Financial Support (XLSM)</li></ul>
""" + VDOE_CURRENT

VDOE_PARTIAL = """
<h2>2025-2026</h2>
<ul><li>Table 1: Membership (XLSX)</li></ul>
""" + VDOE_CURRENT

APA_CURRENT = (
    '<a href="https://www.apa.virginia.gov/local-government/reports/'
    'comparative-reports/24854">Comparative Report</a>'
)
APA_NEWER = APA_CURRENT.replace("24854", "26100")

SYIP_LAYER_CURRENT = {
    "editingInfo": {"lastEditDate": METADATA["transportation"]["service_last_edit_ms"]}
}
SYIP_STATS_CURRENT = {
    "features": [
        {
            "attributes": {
                "n": METADATA["transportation"]["summary_layer_projects"],
                "yr": str(METADATA["transportation"]["syip_first_year"]),
            }
        }
    ]
}


def _ckan(years):
    # years: {year: [resource names]}
    return {
        "result": {
            "results": [
                {
                    "name": f"taxable-sales-data-by-locality-year-{year}",
                    "metadata_modified": (
                        METADATA["taxable_sales"][
                            "latest_dataset_metadata_modified"
                        ]
                        if year == 2025
                        else "2026-01-01T00:00:00"
                    ),
                    "resources": [{"name": name} for name in names],
                }
                for year, names in years.items()
            ]
        }
    }


TAXABLE_CURRENT = _ckan(
    {
        2024: ["year 2024 all counties", "year 2024-Q1 all counties"],
        2025: ["year 2025-Q1 all counties", "full year 2025 - all counties"],
        2026: ["year 2026-Q1 all counties"],
    }
)
TAXABLE_NEWER = _ckan(
    {
        2025: ["full year 2025 - all counties"],
        2026: ["full year 2026 - all counties"],
    }
)


def _fetchers(
    vdoe=VDOE_CURRENT, apa=APA_CURRENT, layer=None, stats=None,
    taxable=None,
):
    return {
        "schools": lambda: parse_vdoe(vdoe),
        "local_government": lambda: parse_apa(apa),
        "transportation": lambda: parse_syip(
            layer or SYIP_LAYER_CURRENT, stats or SYIP_STATS_CURRENT
        ),
        "taxable_sales": lambda: parse_taxable_sales(
            taxable or TAXABLE_CURRENT
        ),
        "general_fund": lambda: probe_next_year(
            2025, "https://x/{year}", lambda u: 404
        ),
        "regional_authorities": lambda: {"probe_statuses": {
            url: 200
            for url in METADATA["regional_authorities"]["probe_urls"]
        }},
        "referenda_2026": lambda: {"probe_statuses": {
            url: 200
            for url in METADATA["referenda_2026"]["probe_urls"]
        }},
        "meals_lodging": lambda: {
            "tot_chart_sha256": METADATA["meals_lodging"]["tot_chart_sha256"],
            "cooper_status": 200,
        },
        "bls_oews": lambda: probe_next_year(2025, "https://x/{year}", lambda u: 404),
        "boundaries": lambda: probe_next_year(
            2025, "https://x/{year}", lambda u: 404
        ),
    }


def test_recorded_metadata_matches_datasets():
    assert METADATA["schools"]["fiscal_year"] == 2025
    assert METADATA["local_government"]["report_id"] == 24854
    assert METADATA["transportation"]["syip_first_year"] == 2027
    assert METADATA["transportation"]["syip_last_year"] == 2032
    # Expended-to-date snapshot fields ride the same SYIP watch:
    # a service edit/count/year move refreshes plan + expended.
    assert METADATA["transportation"]["expended_retrieved_at"] == "2026-12-11"
    assert METADATA["transportation"]["expended_mapped_total"] == 10011007639
    assert METADATA["transportation"]["expended_unmapped_total"] == 3075008037
    assert METADATA["transportation"]["expended_top_rows"] == 929
    assert METADATA["transportation"]["expended_anomalies"][
        "expended_over_estimate_mapped"] == 177
    runbook = " ".join(RUNBOOKS["transportation"])
    assert "transportation_expended_top_projects.csv" in runbook
    assert "living snapshot" in runbook
    assert "69.9% uncoded" in runbook
    assert METADATA["taxable_sales"]["latest_calendar_year"] == 2025
    assert METADATA["taxable_sales"]["first_calendar_year"] == 2022
    assert METADATA["general_fund"]["fiscal_year"] == 2025
    assert METADATA["general_fund"]["audited_total"] == 34_099_267_000
    assert METADATA["general_fund"]["cash_total"] == 34_025_179_000
    assert METADATA["bls_oews"]["vintage"] == "May 2025"
    assert METADATA["boundaries"]["year"] == 2025
    assert METADATA["schools"]["nces_ccd_year"] == "2024-25"
    assert METADATA["schools"]["nutrition_eligibility_date"] == "2024-10-31"
    assert METADATA["regional_authorities"]["fiscal_year"] == 2025
    assert METADATA["regional_authorities"][
        "distinct_map_localities"] == 31
    assert len(METADATA["regional_authorities"]["probe_urls"]) == 4


def test_parse_vdoe_newest_year_and_tables():
    observed = parse_vdoe(VDOE_NEWER)
    assert observed["school_year"] == "2025-2026"
    assert observed["fiscal_year"] == 2026
    assert observed["finance_tables_posted"] == ["Table 12", "Table 13", "Table 15"]
    partial = parse_vdoe(VDOE_PARTIAL)
    assert partial["finance_tables_posted"] == []


def test_parse_vdoe_rejects_structure_change():
    try:
        parse_vdoe("<p>no years here</p>")
    except ParseError:
        pass
    else:
        raise AssertionError("expected ParseError")


def test_parse_apa_report_ids():
    assert parse_apa(APA_CURRENT) == {
        "report_ids": [24854],
        "latest_report_id": 24854,
    }
    try:
        parse_apa("<p>no links</p>")
    except ParseError:
        pass
    else:
        raise AssertionError("expected ParseError")


def test_parse_syip_metadata():
    observed = parse_syip(SYIP_LAYER_CURRENT, SYIP_STATS_CURRENT)
    assert observed["summary_layer_projects"] == 2736
    assert observed["current_year"] == 2027
    assert observed["service_last_edit_utc"] == "2026-10-14T19:21:39Z"
    try:
        parse_syip({}, {})
    except ParseError:
        pass
    else:
        raise AssertionError("expected ParseError")


def test_parse_taxable_sales_annual_vs_quarterly():
    observed = parse_taxable_sales(TAXABLE_CURRENT)
    assert observed["latest_calendar_year"] == 2025
    assert observed["partial_years"] == [2026]
    try:
        parse_taxable_sales({"result": {"results": []}})
    except ParseError:
        pass
    else:
        raise AssertionError("expected ParseError")


def test_newer_taxable_year_is_change():
    exit_code, results = run_checks(
        METADATA, _fetchers(taxable=TAXABLE_NEWER)
    )
    assert exit_code == EXIT_CHANGE
    taxable = results[3]
    assert taxable["status"] == "change"
    assert "CY2026" in taxable["changes"][0]


def test_no_change_exit_ok():
    exit_code, results = run_checks(METADATA, _fetchers())
    assert exit_code == EXIT_OK
    assert {result["status"] for result in results} == {"no-change"}


def test_newer_vdoe_year_is_change():
    exit_code, results = run_checks(METADATA, _fetchers(vdoe=VDOE_NEWER))
    assert exit_code == EXIT_CHANGE
    schools = results[0]
    assert schools["status"] == "change"
    assert "2025-2026" in schools["changes"][0]


def test_partial_vdoe_year_warns_tables_missing():
    exit_code, results = run_checks(METADATA, _fetchers(vdoe=VDOE_PARTIAL))
    assert exit_code == EXIT_CHANGE
    assert any("not all posted" in change for change in results[0]["changes"])


def test_newer_apa_report_is_change():
    exit_code, results = run_checks(METADATA, _fetchers(apa=APA_NEWER))
    assert exit_code == EXIT_CHANGE
    assert results[1]["status"] == "change"
    assert "26100" in results[1]["changes"][0]


def test_syip_edit_is_change():
    layer = {"editingInfo": {"lastEditDate": 1893456000000}}
    stats = {"features": [{"attributes": {"n": 2900, "yr": "2028"}}]}
    exit_code, results = run_checks(METADATA, _fetchers(layer=layer, stats=stats))
    assert exit_code == EXIT_CHANGE
    assert len(results[2]["changes"]) == 3


def test_fetch_failure_exit_and_change_wins():
    fetchers = _fetchers(vdoe=VDOE_NEWER)

    def blocked():
        raise FetchError("could not fetch https://www.doe.virginia.gov/: HTTP 403")

    fetchers["schools"] = blocked
    exit_code, results = run_checks(METADATA, fetchers)
    assert exit_code == EXIT_FETCH_FAILURE
    assert results[0]["status"] == "fetch-failure"

    fetchers["local_government"] = lambda: parse_apa(APA_NEWER)
    exit_code, _ = run_checks(METADATA, fetchers)
    assert exit_code == EXIT_CHANGE


def test_parse_failure_exit():
    fetchers = _fetchers()
    fetchers["local_government"] = lambda: parse_apa("<p>moved</p>")
    exit_code, results = run_checks(METADATA, fetchers)
    assert exit_code == EXIT_PARSE_FAILURE
    assert results[1]["status"] == "parse-failure"


def test_main_offline_no_change(tmp_path, capsys):
    vdoe = tmp_path / "vdoe.html"
    apa = tmp_path / "apa.html"
    layer = tmp_path / "layer.json"
    stats = tmp_path / "stats.json"
    vdoe.write_text(VDOE_CURRENT, encoding="utf-8")
    apa.write_text(APA_CURRENT, encoding="utf-8")
    layer.write_text(json.dumps(SYIP_LAYER_CURRENT), encoding="utf-8")
    stats.write_text(json.dumps(SYIP_STATS_CURRENT), encoding="utf-8")
    taxable = tmp_path / "ckan.json"
    taxable.write_text(json.dumps(TAXABLE_CURRENT), encoding="utf-8")
    code = main(
        [
            "--vdoe-file",
            str(vdoe),
            "--apa-file",
            str(apa),
            "--syip-layer-file",
            str(layer),
            "--syip-stats-file",
            str(stats),
            "--taxable-sales-file",
            str(taxable),
            "--general-fund-status",
            "404",
            "--bls-status",
            "404",
            "--census-status",
            "404",
        ]
    )
    assert code == EXIT_OK
    assert "No change" in capsys.readouterr().out


def test_probe_next_year_existence():
    assert probe_next_year(2025, "https://x/{year}", lambda u: 404) == {
        "latest_year": 2025,
        "probe_status": 404,
    }
    assert probe_next_year(2025, "https://x/{year}", lambda u: 200)[
        "latest_year"
    ] == 2026
    try:
        probe_next_year(2025, "https://x/{year}", lambda u: 403)
    except FetchError:
        pass
    else:
        raise AssertionError("expected FetchError")


def test_newer_bls_and_census_are_changes():
    fetchers = _fetchers()
    fetchers["bls_oews"] = lambda: probe_next_year(
        2025, "https://x/{year}", lambda u: 200
    )
    fetchers["boundaries"] = lambda: probe_next_year(
        2025, "https://x/{year}", lambda u: 200
    )
    exit_code, results = run_checks(METADATA, fetchers)
    assert exit_code == EXIT_CHANGE
    by_source = {r["source"]: r for r in results}
    assert "May 2026" in by_source["bls_oews"]["changes"][0]
    assert "2026" in by_source["boundaries"]["changes"][0]


def test_newer_acfr_is_general_fund_change():
    fetchers = _fetchers()
    fetchers["general_fund"] = lambda: probe_next_year(
        2025, "https://x/{year}", lambda u: 200
    )
    exit_code, results = run_checks(METADATA, fetchers)
    assert exit_code == EXIT_CHANGE
    by_source = {r["source"]: r for r in results}
    assert by_source["general_fund"]["status"] == "change"
    assert "FY2026" in by_source["general_fund"]["changes"][0]



def test_moved_authority_report_url_is_change():
    fetchers = _fetchers()
    urls = METADATA["regional_authorities"]["probe_urls"]
    fetchers["regional_authorities"] = lambda: {"probe_statuses": {
        url: (404 if url == urls[0] else 200) for url in urls}}
    exit_code, results = run_checks(METADATA, fetchers)
    assert exit_code == EXIT_CHANGE
    by_source = {r["source"]: r for r in results}
    assert by_source["regional_authorities"]["status"] == "change"
    assert "by hand" in by_source["regional_authorities"]["changes"][0]


def test_moved_referenda_probe_url_is_change():
    assert METADATA["referenda_2026"]["passed"] == 15
    assert METADATA["referenda_2026"]["collecting"] == 0
    assert len(METADATA["referenda_2026"]["probe_urls"]) == 2
    fetchers = _fetchers()
    urls = METADATA["referenda_2026"]["probe_urls"]
    fetchers["referenda_2026"] = lambda: {"probe_statuses": {
        url: (404 if url == urls[0] else 200) for url in urls}}
    exit_code, results = run_checks(METADATA, fetchers)
    assert exit_code == EXIT_CHANGE
    by_source = {r["source"]: r for r in results}
    assert by_source["referenda_2026"]["status"] == "change"
    assert "manual" in by_source["referenda_2026"]["changes"][0]


def test_changed_tot_chart_hash_is_change():
    assert METADATA["meals_lodging"]["meals_reported"] == 82
    assert METADATA["meals_lodging"]["meals_not_reported"] == 51
    assert METADATA["meals_lodging"]["tot_chart_updated"] == "2026-07-28"
    fetchers = _fetchers()
    fetchers["meals_lodging"] = lambda: {
        "tot_chart_sha256": "0" * 64, "cooper_status": 200}
    exit_code, results = run_checks(METADATA, fetchers)
    assert exit_code == EXIT_CHANGE
    by_source = {r["source"]: r for r in results}
    assert by_source["meals_lodging"]["status"] == "change"
    assert "re-profile" in by_source["meals_lodging"]["changes"][0]
