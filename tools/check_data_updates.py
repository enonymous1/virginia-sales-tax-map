#!/usr/bin/env python3
"""Check the annual context layers for newer source vintages.

The school, local-government, transportation, taxable-sales, and
state General Fund layers are one-year snapshots (VDOE
Superintendent's Annual Report, APA Comparative Report, VDOT
SYIP, Virginia Tax taxable sales by locality, Department of
Accounts ACFR + Comptroller preliminary General Fund report). Their recorded vintages live in
data/source_metadata.json. This watcher fetches each source's index
or dataset metadata, compares it with the recorded vintage, and
reports what moved, with the per-source refresh checklist from
docs/updating-data.md. It is a *watcher*, not an updater: it never
edits data. A human re-extracts and verifies before any data change,
exactly as with the rate and fiscal checkers.

Sources checked (one polite fetch each; SYIP takes two small
metadata queries):

* Schools: the VDOE Superintendent's Annual Report page lists one
  section per school year ("2024-2025", ...). A newer section than
  the recorded school year means new tables. Note: doe.virginia.gov
  bot-blocks some datacenter IPs with HTTP 403; that surfaces as a
  fetch failure whose checklist says to check the page by hand.
* Local government: the APA local-government landing page links the
  latest Comparative Report (comparative-reports/<id>). A different
  report id than recorded means a newer fiscal year or a further
  amended report (the APA planned one for FY2025's late reporters).
* Taxable sales: the Virginia Open Data Portal (CKAN) carries one
  "Taxable Sales Data by Locality year YYYY" dataset per calendar
  year. A dataset for a newer year whose resources include the
  annual (non-quarterly) workbook means a new calendar year is
  published; quarterly-only years ahead of it are normal and
  informational only. The
  recorded year's dataset metadata_modified moving also flags a
  re-publication worth checking.
* BLS OEWS wages (payroll-estimate statewide tier): the May
  release URL for the year after the recorded vintage is probed;
  HTTP 200 means a newer wage table exists, 404 means not yet.
* Census boundaries: the cartographic boundary zip URL for the
  year after the recorded vintage is probed the same way (the
  file rarely changes Virginia shapes, but the check is one HEAD).
* NCES CCD directory and VDOE nutrition eligibility ride along
  with the schools refresh; they are explicit checklist sub-checks
  in the schools runbook, with vintages recorded in the metadata.
* State General Fund: the Department of Accounts ACFR index page
  for the year after the recorded fiscal year is existence-probed
  (200 means the audited report is published; the Comptroller's
  preliminary cash-basis report for that year, RD451 for FY2025,
  appears months earlier and is re-extracted in the same refresh).
* Regional authorities: next-year RD report numbers (RD554/
  RD856/RD963 for FY2025) are not predictable, so the watcher
  existence-probes the four recorded FY2025 report URLs (a move
  or removal flags) and the runbook carries the manual next-FY
  check (HRTAC/NVTA JCTA reports, CVTA audit via APA/cvtava.org,
  Williamsburg Tourism Council report) each fall.
* Nov 2026 referenda: ordinance status moves weekly and no
  feed tracks it, so the watcher existence-probes the recorded
  ELECT official-results and Virginia Tax rate URLs (a move or
  removal flags) and the runbook carries the manual ordinance +
  Virginia Tax 2027 effective-date check. It never flips a
  locality to collecting on its own.
* Meals + lodging: the Virginia Tax TOT rate chart Excel is
  hashed (SHA-256) against the recorded file -- any republication
  flags a full row re-profile -- and the Weldon Cooper excise
  table URL is existence-probed. Meals vintages move yearly;
  blank stays not reported, never zero.
* Transportation: the SYIP ArcGIS FeatureServer summary layer
  reports editingInfo.lastEditDate, and a statistics query returns
  the project count and CURRENT_YEAR. Any of those moving means the
  dataset was re-published (new SYIP cycle or an in-cycle edit) and
  both the plan datasets and the expended-to-date snapshot
  (TOTAL_EXPEND top-eight per locality) need re-extracting together.

Exit codes:
    0  no change (every source matches its recorded vintage)
    2  change found at one or more sources; human refresh needed
    3  fetch failure (network/HTTP, after one retry)
    4  parse failure (source structure changed; parser attention)

When several apply, change (2) wins, then parse (4), then fetch (3);
the findings list every source's result either way.

Usage:
    python3 tools/check_data_updates.py [--json] [--output-md PATH]
    python3 tools/check_data_updates.py --vdoe-file page.html \
        --apa-file landing.html --syip-layer-file layer.json \
        --syip-stats-file stats.json \
        --taxable-sales-file ckan.json               # offline
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
METADATA_PATH = REPO_ROOT / "data" / "source_metadata.json"

USER_AGENT = (
    "virginia-sales-tax-map data-refresh watcher "
    "(+https://github.com/enonymous1/virginia-sales-tax-map; "
    "monthly check for new VDOE/APA/SYIP/taxable-sales vintages, "
    "contact via GitHub issues)"
)
TIMEOUT_SECONDS = 30
MAX_RESPONSE_BYTES = 25_000_000

EXIT_OK = 0
EXIT_CHANGE = 2
EXIT_FETCH_FAILURE = 3
EXIT_PARSE_FAILURE = 4

VDOE_URL = (
    "https://www.doe.virginia.gov/data-policy-funding/data-reports/"
    "statistics-reports/superintendent-s-annual-report"
)
APA_INDEX_URL = "https://www.apa.virginia.gov/local-government"
TAXABLE_SALES_CKAN_URL = (
    "https://data.virginia.gov/api/3/action/package_search"
    "?q=name:taxable-sales-data-by-locality-year-*&rows=100"
)
BLS_OEWS_URL_TEMPLATE = "https://www.bls.gov/oes/{year}/may/oessrcst.htm"
ACFR_PAGE_URL_TEMPLATE = (
    "https://www.doa.virginia.gov/reports/ACFReport/"
    "{year}-ACFReport.shtml"
)
CENSUS_BOUNDARY_URL_TEMPLATE = (
    "https://www2.census.gov/geo/tiger/GENZ{year}/shp/"
    "cb_{year}_us_county_500k.zip"
)
SYIP_FEATURESERVER_URL = (
    "https://services.arcgis.com/p5v98VHDX9Atv3l7/arcgis/rest/"
    "services/SYIP_Approved_Projects/FeatureServer"
)

SCHOOL_YEAR_RE = re.compile(r"\b(20\d{2})-(20\d{2})\b")
APA_REPORT_RE = re.compile(r"comparative-reports/(\d+)")
# Finance/staffing tables the school layer needs before a refresh is
# worthwhile; a new year section without them is still reported, as
# a partial publication.
REQUIRED_SCHOOL_TABLES = ("Table 12", "Table 13", "Table 15")


class FetchError(Exception):
    pass


class ParseError(Exception):
    pass


def fetch_bytes(url: str) -> bytes:
    """Fetch politely: one retry, clear User-Agent, timeout."""
    if not url.startswith("https://"):
        raise FetchError(f"refusing non-HTTPS URL: {url}")
    last_error: Exception | None = None
    for attempt in range(2):
        request = urllib.request.Request(  # noqa: S310 - HTTPS enforced above
            url, headers={"User-Agent": USER_AGENT}
        )
        try:
            with urllib.request.urlopen(  # noqa: S310 - HTTPS enforced above
                request, timeout=TIMEOUT_SECONDS
            ) as response:
                payload = response.read(MAX_RESPONSE_BYTES + 1)
                if len(payload) > MAX_RESPONSE_BYTES:
                    raise FetchError("response exceeds size cap")
                return payload
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            last_error = error
            if attempt == 0:
                time.sleep(5)
    raise FetchError(f"could not fetch {url}: {last_error}")


def fetch_status(url: str) -> int:
    """HEAD probe returning the HTTP status (404 is an answer)."""
    if not url.startswith("https://"):
        raise FetchError(f"refusing non-HTTPS URL: {url}")
    last_error: Exception | None = None
    for attempt in range(2):
        request = urllib.request.Request(  # noqa: S310 - HTTPS enforced
            url, method="HEAD", headers={"User-Agent": USER_AGENT}
        )
        try:
            with urllib.request.urlopen(  # noqa: S310
                request, timeout=TIMEOUT_SECONDS
            ) as response:
                return response.status
        except urllib.error.HTTPError as error:
            return error.code
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            last_error = error
            if attempt == 0:
                time.sleep(5)
    raise FetchError(f"could not probe {url}: {last_error}")


def probe_next_year(recorded_year: int, url_template: str, probe) -> dict:
    """Observed vintage from an existence probe of recorded+1."""
    next_year = recorded_year + 1
    status = probe(url_template.format(year=next_year))
    if status == 200:
        return {"latest_year": next_year, "probe_status": status}
    if status == 404:
        return {"latest_year": recorded_year, "probe_status": status}
    raise FetchError(
        f"existence probe for {next_year} returned HTTP {status}"
    )


def load_metadata(path: Path = METADATA_PATH) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ParseError(f"could not read {path}: {error}") from error


# --- parsers (synthetic-fixture tested; no scraped copies) --------------


def parse_vdoe(html: str) -> dict:
    """Newest school-year section on the VDOE annual-report page."""
    years = [
        (int(start), int(end))
        for start, end in SCHOOL_YEAR_RE.findall(html)
        if int(end) == int(start) + 1
    ]
    if not years:
        raise ParseError("no school-year sections (YYYY-YYYY) found on VDOE page")
    start, end = max(years)
    # The newest section runs from its first mention to the next
    # year heading; check the finance tables are posted in it.
    section_start = html.find(f"{start}-{end}")
    following = SCHOOL_YEAR_RE.search(html, section_start + 9)
    section = html[section_start : following.start() if following else len(html)]
    tables = [name for name in REQUIRED_SCHOOL_TABLES if name in section]
    return {
        "school_year": f"{start}-{end}",
        "fiscal_year": end,
        "finance_tables_posted": tables,
    }


def parse_apa(html: str) -> dict:
    """Comparative Report ids linked from the APA landing page."""
    report_ids = sorted({int(match) for match in APA_REPORT_RE.findall(html)})
    if not report_ids:
        raise ParseError("no comparative-reports/<id> links found on APA page")
    return {"report_ids": report_ids, "latest_report_id": max(report_ids)}


TAXABLE_DATASET_RE = re.compile(
    r"^taxable-sales-data-by-locality-year-(\d{4})$"
)
# Annual resource names look like "year 2024 all counties" (older
# years) or "full year 2025 - all counties"; quarterly ones insert
# "-Q1" etc. Only the annual workbook is a refresh trigger
# (quarterly sums do not yield the annual total).
TAXABLE_ANNUAL_RESOURCE_RE = re.compile(
    r"^(?:year (\d{4}) all counties|full year (\d{4}) - all counties)$"
)


def parse_taxable_sales(payload: dict) -> dict:
    """Newest calendar year with an annual workbook, from CKAN search."""
    try:
        results = payload["result"]["results"]
    except (KeyError, TypeError) as error:
        raise ParseError(f"unexpected CKAN search shape: {error}") from error
    annual_years = []
    partial_years = []
    modified_by_year = {}
    for dataset in results:
        match = TAXABLE_DATASET_RE.match(dataset.get("name", ""))
        if not match:
            continue
        year = int(match.group(1))
        modified_by_year[year] = dataset.get("metadata_modified")
        annual = any(
            TAXABLE_ANNUAL_RESOURCE_RE.match(resource.get("name", ""))
            for resource in dataset.get("resources", [])
        )
        (annual_years if annual else partial_years).append(year)
    if not annual_years:
        raise ParseError(
            "no taxable-sales dataset with an annual workbook in CKAN results"
        )
    latest = max(annual_years)
    return {
        "latest_calendar_year": latest,
        "annual_years": sorted(annual_years),
        "partial_years": sorted(
            year for year in partial_years if year > latest
        ),
        "latest_dataset_metadata_modified": modified_by_year.get(latest),
        "metadata_modified_by_year": {
            str(year): modified
            for year, modified in sorted(modified_by_year.items())
        },
    }


def parse_syip(layer: dict, stats: dict) -> dict:
    """Last-edit, project count, and program year from SYIP metadata."""
    try:
        last_edit_ms = int(layer["editingInfo"]["lastEditDate"])
        attributes = stats["features"][0]["attributes"]
        count = int(attributes["n"])
        current_year = int(attributes["yr"])
    except (KeyError, IndexError, TypeError, ValueError) as error:
        raise ParseError(f"unexpected SYIP metadata shape: {error}") from error
    return {
        "service_last_edit_ms": last_edit_ms,
        "service_last_edit_utc": datetime.fromtimestamp(
            last_edit_ms / 1000, UTC
        ).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "summary_layer_projects": count,
        "current_year": current_year,
    }


def syip_stats_url() -> str:
    query = urllib.parse.urlencode(
        {
            "where": "1=1",
            "outStatistics": json.dumps(
                [
                    {
                        "statisticType": "count",
                        "onStatisticField": "UPC",
                        "outStatisticFieldName": "n",
                    },
                    {
                        "statisticType": "max",
                        "onStatisticField": "CURRENT_YEAR",
                        "outStatisticFieldName": "yr",
                    },
                ]
            ),
            "f": "json",
        }
    )
    return f"{SYIP_FEATURESERVER_URL}/0/query?{query}"


# --- comparison ----------------------------------------------------------


def compare_schools(recorded: dict, observed: dict) -> list[str]:
    changes = []
    if observed["fiscal_year"] != recorded["fiscal_year"]:
        changes.append(
            f"newest VDOE school year is {observed['school_year']} "
            f"(FY{observed['fiscal_year']}); dataset records "
            f"{recorded['school_year']} (FY{recorded['fiscal_year']})"
        )
        posted = observed["finance_tables_posted"]
        if len(posted) < len(REQUIRED_SCHOOL_TABLES):
            changes.append(
                "finance tables not all posted yet for the new year "
                f"(found: {', '.join(posted) or 'none'}; need "
                f"{', '.join(REQUIRED_SCHOOL_TABLES)}) — wait for the "
                "full table set before refreshing"
            )
    return changes


def compare_local_government(recorded: dict, observed: dict) -> list[str]:
    changes = []
    if observed["latest_report_id"] != recorded["report_id"]:
        changes.append(
            f"APA landing page links Comparative Report "
            f"{observed['latest_report_id']}; dataset records "
            f"{recorded['report_id']} (FY{recorded['fiscal_year']} "
            f"amended {recorded['amended_date']}). A different id is a "
            "newer fiscal year or a further amended report — open it "
            "and check which"
        )
    return changes


def compare_taxable_sales(recorded: dict, observed: dict) -> list[str]:
    changes = []
    if observed["latest_calendar_year"] != recorded["latest_calendar_year"]:
        changes.append(
            f"newest annual taxable-sales workbook is CY"
            f"{observed['latest_calendar_year']}; dataset records "
            f"CY{recorded['first_calendar_year']}-"
            f"CY{recorded['latest_calendar_year']}"
        )
    elif (
        observed["metadata_modified_by_year"].get(
            str(recorded["latest_calendar_year"])
        )
        != recorded["latest_dataset_metadata_modified"]
    ):
        changes.append(
            f"CY{recorded['latest_calendar_year']} taxable-sales "
            "dataset metadata_modified moved to "
            f"{observed['metadata_modified_by_year'].get(str(recorded['latest_calendar_year']))}; "
            f"recorded {recorded['latest_dataset_metadata_modified']} "
            "-- check whether the annual workbook was re-published "
            "with revised figures"
        )
    # Quarterly-only years ahead of the annual workbook are normal
    # (they appear through the year) and stay informational in the
    # observed payload; the annual workbook arriving is the trigger.
    return changes


def compare_transportation(recorded: dict, observed: dict) -> list[str]:
    changes = []
    if observed["current_year"] != recorded["syip_first_year"]:
        changes.append(
            f"SYIP CURRENT_YEAR is {observed['current_year']}; dataset "
            f"records FY{recorded['syip_first_year']}-"
            f"FY{recorded['syip_last_year']} — a new SYIP cycle"
        )
    if observed["service_last_edit_ms"] != recorded["service_last_edit_ms"]:
        changes.append(
            f"SYIP service last edited {observed['service_last_edit_utc']}; "
            f"dataset retrieved {recorded['retrieved_at']} from the "
            f"{recorded['service_last_edit_utc']} edit"
        )
    if observed["summary_layer_projects"] != recorded["summary_layer_projects"]:
        changes.append(
            f"summary layer holds {observed['summary_layer_projects']} "
            f"projects; dataset records {recorded['summary_layer_projects']}"
        )
    return changes


def compare_general_fund(recorded: dict, observed: dict) -> list[str]:
    if observed["latest_year"] != recorded["fiscal_year"]:
        return [
            f"Department of Accounts ACFR for FY"
            f"{observed['latest_year']} is published; General Fund "
            f"dataset records FY{recorded['fiscal_year']} "
            f"(audited total ${recorded['audited_total']:,}, "
            f"preliminary cash total ${recorded['cash_total']:,})"
        ]
    return []


def compare_regional_authorities(recorded: dict, observed: dict) -> list[str]:
    moved = [
        url for url, status in observed["probe_statuses"].items()
        if status != 200
    ]
    if moved:
        return [
            "recorded FY"
            f"{recorded['fiscal_year']} regional-authority report "
            f"URL(s) no longer return 200: {', '.join(moved)} -- "
            "check for the next fiscal year's HRTAC/NVTA/CVTA/"
            "Historic Triangle reports by hand (RD numbers change "
            "yearly and cannot be probed ahead)"
        ]
    return []


def compare_referenda_2026(recorded: dict, observed: dict) -> list[str]:
    moved = [
        url for url, status in observed["probe_statuses"].items()
        if status != 200
    ]
    if moved:
        return [
            "recorded referenda probe URL(s) no longer return "
            f"200: {', '.join(moved)} -- check ELECT official "
            "results and Virginia Tax 2027 rate dates by hand; "
            "ordinance status as of "
            f"{recorded['as_of']} ({recorded['passed']} passed, "
            f"{recorded['collecting']} collecting) needs a manual "
            "refresh"
        ]
    return []


def compare_meals_lodging(recorded: dict, observed: dict) -> list[str]:
    changes = []
    if observed["tot_chart_sha256"] != recorded["tot_chart_sha256"]:
        changes.append(
            "Virginia Tax TOT rate chart file changed (SHA-256 "
            f"{observed['tot_chart_sha256'][:12]}... != recorded "
            f"{recorded['tot_chart_sha256'][:12]}..., chart updated "
            f"{recorded['tot_chart_updated']}): re-profile all 133 "
            "rows plus town/conditional rows and footnotes by hand; "
            "chart inclusion of regional TOT varies by row"
        )
    if observed["cooper_status"] != 200:
        changes.append(
            "Weldon Cooper meals/TOT excise table no longer returns "
            f"200 (got {observed['cooper_status']}): check for the "
            f"next Virginia Local Tax Rates vintage by hand "
            f"(recorded {recorded['cooper_vintage']}); blank meals "
            "stays not reported, never zero"
        )
    return changes


def compare_bls_oews(recorded: dict, observed: dict) -> list[str]:
    if observed["latest_year"] != recorded["year"]:
        return [
            f"BLS OEWS May {observed['latest_year']} state table is "
            f"published; payroll wages record {recorded['vintage']}"
        ]
    return []


def compare_boundaries(recorded: dict, observed: dict) -> list[str]:
    if observed["latest_year"] != recorded["year"]:
        return [
            f"Census cartographic boundary file for "
            f"{observed['latest_year']} is published; map records "
            f"{recorded['year']}"
        ]
    return []


RUNBOOKS = {
    "schools": [
        "Download the new year's Tables 1, 12, 13, 15, 17b, 18, 19 "
        "(XLSX) from the VDOE page.",
        "Sub-check NCES CCD: download the matching school-year "
        "Common Core of Data school directory (school counts) and "
        "update nces_ccd_year in data/source_metadata.json; if the "
        "new directory is not out yet, keep the recorded vintage "
        "and say so in the refresh commit.",
        "Sub-check nutrition: download the VDOE School Nutrition "
        "free/reduced-price eligibility report for the matching "
        "fall (Oct 31) and update nutrition_eligibility_date; "
        "eligibility %, never meals served.",
        "Re-extract into data/school_divisions.csv (one row per "
        "operating division); re-check the 133-locality crosswalk in "
        "data/locality_schools.csv and EXPECTED_RELATIONSHIPS in "
        "tools/school_data.py for joint-division changes.",
        "Honesty checks: divisions that did not submit tables stay "
        "unavailable, never estimated; sales-tax receipts are the 1% "
        "education return plus 1/8% SOQ, not the return alone; the "
        "illustrative allocation stays labeled pooled/not earmarked.",
        "School capital layer: rebuild data/school_capital.csv from "
        "the new division facilities/debt/ADM plus the APA education "
        "capital/debt, update tools/school_capital_data.py constants "
        "and school_capital in data/source_metadata.json together; "
        "APA and VDOE views are never summed, zero division debt "
        "means locality-paid debt excluded from division books.",
        "If doe.virginia.gov returned 403, open the page in a "
        "browser by hand and compare the newest school-year section "
        "with data/source_metadata.json — the bot block is known.",
    ],
    "local_government": [
        "Open the linked Comparative Report page; confirm fiscal "
        "year and whether it is an original or amended report, and "
        "download the machine-readable Excel workbook.",
        "Re-extract Exhibits A, B, B-2, C, D, E into "
        "data/local_government.csv (133 county-equivalents only, "
        "joined on APA locality code); update EXPECTED_NOT_REPORTED "
        "in tools/local_gov_data.py to the new not-reported set.",
        "Honesty checks: not-reported localities stay blank/"
        "unavailable; Exhibit A vs B inconsistencies stored as "
        "published with a row note; education function overlaps the "
        "school layer and must not be added to it; B-2 local sales "
        "tax is not the 1% local option.",
        "School capital layer: rebuild data/school_capital.csv from "
        "the new education capital/debt plus VDOE facilities/debt; "
        "additional-1% cumulative collections are not open data -- "
        "refresh only from a new Virginia Tax records request or a "
        "locality dashboard, never from cumulative residuals.",
    ],
    "taxable_sales": [
        "Download the new calendar year's annual workbook (the "
        "'year YYYY all counties' XLSX resource, not a quarterly "
        "file) from its data.virginia.gov dataset; a browser "
        "User-Agent may be needed for the download redirect.",
        "Re-extract County + City sheets into "
        "data/taxable_sales.csv (133 localities, final 'Total:' "
        "row per block, miscellaneous row included in categories; "
        "beware the All Counties/Cities + Grand Total rows after "
        "the last locality) and the top-8 NAICS categories into "
        "data/taxable_sales_top_categories.csv; update "
        "STATE_TOTALS/FIRST_YEAR/LATEST_YEAR in "
        "tools/taxable_sales_data.py and roll the four-year window.",
        "Honesty checks: reported taxable sales do not reconcile "
        "with local-option distributions (distributions imply a "
        "larger base; remote/use-tax sales are under-captured) -- "
        "never present them as the base the 1% was charged on; "
        "per-resident uses APA population, unavailable where the "
        "locality had not reported.",
    ],
    "general_fund": [
        "Download the new ACFR Major Governmental Funds statement "
        "(Statement of Revenues, Expenditures, and Changes in Fund "
        "Balances - Governmental Funds) and re-extract the General "
        "Fund function lines into data/general_fund.csv; debt "
        "service combines principal + interest.",
        "Find that fiscal year's Comptroller preliminary "
        "cash-basis General Fund report (RD451 for FY2025; search "
        "the Legislative Information System report library) and "
        "re-extract Expenditures by Function and Significant "
        "Service Area plus the context figures (income tax, "
        "transfers, rebate commitment, distributions to "
        "localities by object, original/final budget).",
        "Update the sales-tax slice from the matching Virginia "
        "Tax annual report via data/fiscal_history.csv (General "
        "Fund column minus the 1% education return), and the "
        "totals/counts in tools/general_fund_data.py and "
        "general_fund in data/source_metadata.json together.",
        "Honesty checks: audited modified-accrual function shares "
        "and preliminary cash service-area shares keep separate "
        "denominators and are never mixed; the fund is pooled, "
        "so the pro-rata slice stays labeled illustrative and "
        "never says the slice funded a program; any rebate "
        "committed at year-end for next-year issue stays out of "
        "the expenditure denominators; adopted-budget figures "
        "are not quoted as actuals.",
    ],
    "bls_oews": [
        "Read the Virginia statewide mean annual wages for Bus "
        "Drivers, School (53-3051) and Janitors and Cleaners "
        "(37-2011) from the new May OEWS state table.",
        "Update the statewide-tier wages + BLS_OEWS_VINTAGE/URL in "
        "tools/school_data.py and bls_oews in "
        "data/source_metadata.json together; regenerate JSON. "
        "Statewide proxies, never division pay -- labels unchanged.",
        "If bls.gov returned 403, the existence probe could not "
        "tell published from unpublished (known bot block, verified "
        "2026-12-11): open the next May OEWS state table in a "
        "browser by hand; a 404 there means not yet released.",
    ],
    "boundaries": [
        "Download the new cb_YYYY_us_county_500k.zip and rebuild "
        "via tools/build_boundaries.py; diff Virginia shapes/"
        "GEOIDs against the recorded file before replacing.",
        "Honesty checks: 133 county-equivalents, 1:1 FIPS join to "
        "rates.csv, Bedford City still absent; update boundaries "
        "in data/source_metadata.json and the Census attribution "
        "year on the page/README in the same commit.",
    ],
    "regional_authorities": [
        "Manual next-FY check (each fall): HRTAC and NVTA annual "
        "reports to the Joint Commission on Transportation "
        "Accountability (new RD numbers; search the LIS report "
        "library), CVTA audited financial statements (APA report "
        "search + cvtava.org resources), Williamsburg Tourism "
        "Council annual report (new RD number).",
        "Re-extract into data/regional_authorities.csv, "
        "data/regional_authority_members.csv, and "
        "data/regional_authority_projects.csv; update constants "
        "in tools/regional_authorities_data.py and "
        "regional_authorities in data/source_metadata.json "
        "(including probe_urls) together. Sales-tax headlines "
        "come from the matching Virginia Tax annual report via "
        "data/fiscal_history.csv.",
        "Honesty checks: authority money is inside pooled SYIP "
        "allocations -- do-not-add labeling stays; per-locality "
        "distributions only where published (NVTA Table 4), "
        "CVTA/Historic Triangle splits stay blank if still "
        "unpublished; HRTAC spending is debt-financed; NoVA "
        "Gateway entries are manually maintained, not audited.",
    ],
    "referenda_2026": [
        "Manual weekly check until every passed locality is "
        "collecting or closed: locality council/board agendas "
        "and minutes for the 15 passed localities (adopted / "
        "advanced / hearing / unknown), then Virginia Tax's "
        "retail sales tax page and locality rate file for "
        "published 2027 effective dates. Washington County "
        "votes Apr 6, 2027.",
        "Re-extract into data/referenda_2026.csv; update "
        "constants in tools/referenda_data.py and referenda_2026 "
        "in data/source_metadata.json (as_of, ordinance_counts, "
        "collecting, probe_urls) together; regenerate JSON. "
        "When a rate actually takes effect, rates.csv changes "
        "through the rate runbook, not here.",
        "Honesty checks: authorized is not adopted is not "
        "collecting; unknown means no action found, not proof "
        "none happened; claimed start dates stay labeled "
        "unresolved (120-day/first-of-month vs calendar-quarter "
        "conflict) until Virginia Tax publishes the date.",
    ],
    "meals_lodging": [
        "Download the Virginia Tax TOT rate chart Excel from "
        "tax.virginia.gov/facts-figures; record its site-label "
        "updated date, sheet-header as-of date, and SHA-256. "
        "Re-profile: 133 county/city rows, town rows, conditional "
        "rows (Richmond TID, Sandbridge), footnote flat bed taxes, "
        "and which rows include regional TOT (3% Northern Virginia "
        "58.1-1743(A)/1744, 1% six Hampton Roads district cities "
        "58.1-1743(B) -- never infer from the sales-tax region).",
        "Check Weldon Cooper Virginia Local Tax Rates for a newer "
        "vintage; re-extract the meals excise table. Blank/absent "
        "meals = not reported, never zero; keep locality-verified "
        "overrides with effective dates and re-verify each one.",
        "Re-extract into data/meals_lodging.csv; update constants "
        "in tools/meals_lodging_data.py and meals_lodging in "
        "data/source_metadata.json (hash, dates, counts) together; "
        "regenerate JSON. VRLTA study is cross-check only.",
        "Honesty checks: county meals cap 6% (58.1-3833), "
        "city/town uncapped; county TOT uncapped with tourism "
        "earmark band; flat bed tax never folded into a "
        "percentage; town overlays noted, not modeled as county "
        "rates; unverified TOT splits stay blank.",
    ],
    "transportation": [
        "Re-download both SYIP layers (point summary + line) from "
        "the ArcGIS FeatureServer; dedupe by UPC preferring the "
        "summary layer.",
        "Re-aggregate into data/transportation_projects.csv, "
        "data/transportation_top_projects.csv (top eight by "
        "estimate), and data/transportation_expended_top_projects.csv "
        "(top eight by TOTAL_EXPEND, same-row PE/RW/CN expended + "
        "estimate + allocations, blanks blank); update the universe "
        "accounting and expended-snapshot constants "
        "(retrieved/summary/line-only/canceled/town/mapped, "
        "UNMAPPED_JURISDICTIONS, mapped/unmapped/top expended "
        "totals, anomaly counts, EXPENDED_RETRIEVED_AT) in "
        "tools/transportation_data.py and the transportation "
        "expended_* fields in data/source_metadata.json together.",
        "Honesty checks: SYIP is a plan, not actuals; funding is "
        "pooled (CTF/federal/regional/local), so no project is "
        "'paid by' a locality's sales tax and expended dollars are "
        "mixed funds, not sales tax; allocations are neither cash "
        "spent nor the current estimate; expended is a date-stamped "
        "living snapshot (completed/waiting-closure projects drop "
        "out of later cycles, cumulatives can fall), with no annual "
        "or fund-source split shown; maintenance/operations stay "
        "outside the SYIP capital label; district-wide/multi/"
        "statewide projects stay unmapped and disclosed; canceled "
        "projects excluded and tallied. Do not revive the General "
        "Assembly coded-actuals alternative (69.9% uncoded) as a "
        "choropleth, ranking, or ratio.",
    ],
}

SOURCE_LABELS = {
    "schools": "Schools — VDOE Superintendent's Annual Report",
    "local_government": "Local government — APA Comparative Report",
    "transportation": "Transportation — VDOT SYIP",
    "regional_authorities": "Regional authorities — HRTAC/NVTA/CVTA/Historic Triangle",
    "referenda_2026": "Nov 2026 referenda — ELECT + Virginia Tax",
    "meals_lodging": "Meals + lodging — Virginia Tax TOT chart + Weldon Cooper",
    "taxable_sales": "Taxable sales — Virginia Tax by locality",
    "general_fund": "State General Fund — DOA ACFR + Comptroller RD451",
    "bls_oews": "Payroll wages — BLS OEWS Virginia statewide means",
    "boundaries": "Boundaries — Census cartographic boundary file",
}


def check_source(key: str, recorded: dict, fetch) -> dict:
    """fetch() returns the observed dict or raises Fetch/ParseError."""
    result = {"source": key, "recorded": recorded, "status": "no-change"}
    try:
        observed = fetch()
    except FetchError as error:
        result.update(status="fetch-failure", error=str(error))
        return result
    except ParseError as error:
        result.update(status="parse-failure", error=str(error))
        return result
    result["observed"] = observed
    comparer = {
        "schools": compare_schools,
        "local_government": compare_local_government,
        "transportation": compare_transportation,
        "taxable_sales": compare_taxable_sales,
        "general_fund": compare_general_fund,
        "regional_authorities": compare_regional_authorities,
        "referenda_2026": compare_referenda_2026,
        "meals_lodging": compare_meals_lodging,
        "bls_oews": compare_bls_oews,
        "boundaries": compare_boundaries,
    }[key]
    changes = comparer(recorded, observed)
    if changes:
        result.update(status="change", changes=changes)
    return result


def run_checks(metadata: dict, fetchers: dict) -> tuple[int, list[dict]]:
    results = [
        check_source(key, metadata[key], fetchers[key])
        for key in (
            "schools", "local_government", "transportation",
            "taxable_sales", "general_fund", "regional_authorities",
            "referenda_2026", "meals_lodging", "bls_oews", "boundaries",
        )
    ]
    statuses = {result["status"] for result in results}
    if "change" in statuses:
        return EXIT_CHANGE, results
    if "parse-failure" in statuses:
        return EXIT_PARSE_FAILURE, results
    if "fetch-failure" in statuses:
        return EXIT_FETCH_FAILURE, results
    return EXIT_OK, results


def render_markdown(exit_code: int, results: list[dict]) -> str:
    lines = ["# Annual data-refresh check", ""]
    if exit_code == EXIT_OK:
        lines.append(
            "No change: VDOE, APA, SYIP, taxable-sales, General "
            "Fund, regional-authority report URLs, referenda probe "
            "URLs, meals/lodging TOT chart hash + Cooper table, "
            "BLS OEWS, and "
            "Census boundary sources all match the "
            "vintages recorded in `data/source_metadata.json`."
        )
    for result in results:
        lines += ["", f"## {SOURCE_LABELS[result['source']]}", ""]
        status = result["status"]
        if status == "no-change":
            lines.append(
                f"No change. Observed: `{json.dumps(result['observed'], sort_keys=True)}`"
            )
            continue
        if status == "change":
            lines.append("**Change detected:**")
            lines += [f"- {change}" for change in result["changes"]]
        elif status == "fetch-failure":
            lines.append(f"**Fetch failure:** {result['error']}")
        else:
            lines.append(f"**Parse failure:** {result['error']}")
        lines += ["", "Refresh checklist (docs/updating-data.md):"]
        lines += [f"- [ ] {step}" for step in RUNBOOKS[result["source"]]]
        lines += [
            "- [ ] Regenerate JSON: `python3 tools/build_data.py`",
            "- [ ] Gates: `python3 tools/validate_data.py`, "
            "`python3 tools/build_data.py --check`, ruff, pytest, "
            "`node --check assets/app.js`",
            "- [ ] Update `data/source_metadata.json`, "
            "docs/data-sources.md, CHANGELOG.md, and screenshots if "
            "figures on the page changed",
            "- [ ] Never auto-commit figures: a human verifies the "
            "new vintage first",
        ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit JSON findings")
    parser.add_argument("--output-md", type=Path, help="write Markdown findings here")
    parser.add_argument("--metadata-file", type=Path, default=METADATA_PATH)
    parser.add_argument("--vdoe-file", type=Path, help="offline VDOE page HTML")
    parser.add_argument("--apa-file", type=Path, help="offline APA landing HTML")
    parser.add_argument("--syip-layer-file", type=Path, help="offline layer JSON")
    parser.add_argument("--syip-stats-file", type=Path, help="offline stats JSON")
    parser.add_argument(
        "--taxable-sales-file", type=Path, help="offline CKAN search JSON"
    )
    parser.add_argument(
        "--bls-status", type=int,
        help="offline HTTP status for the next-year BLS probe",
    )
    parser.add_argument(
        "--general-fund-status", type=int,
        help="offline HTTP status for the next-year ACFR probe",
    )
    parser.add_argument(
        "--regional-authorities-status", type=int,
        help="offline HTTP status for recorded authority report probes",
    )
    parser.add_argument(
        "--referenda-status", type=int,
        help="offline HTTP status for recorded referenda probes",
    )
    parser.add_argument(
        "--meals-lodging-sha256", type=str,
        help="offline SHA-256 of the Virginia Tax TOT chart file",
    )
    parser.add_argument(
        "--cooper-status", type=int,
        help="offline HTTP status for the Weldon Cooper excise table",
    )
    parser.add_argument(
        "--census-status", type=int,
        help="offline HTTP status for the next-year Census probe",
    )
    args = parser.parse_args(argv)

    try:
        metadata = load_metadata(args.metadata_file)
    except ParseError as error:
        print(f"parse failure: {error}", file=sys.stderr)
        return EXIT_PARSE_FAILURE

    def fetch_vdoe() -> dict:
        if args.vdoe_file:
            return parse_vdoe(args.vdoe_file.read_text(encoding="utf-8"))
        return parse_vdoe(fetch_bytes(VDOE_URL).decode("utf-8", "replace"))

    def fetch_apa() -> dict:
        if args.apa_file:
            return parse_apa(args.apa_file.read_text(encoding="utf-8"))
        return parse_apa(fetch_bytes(APA_INDEX_URL).decode("utf-8", "replace"))

    def fetch_syip() -> dict:
        if args.syip_layer_file and args.syip_stats_file:
            layer = json.loads(args.syip_layer_file.read_text(encoding="utf-8"))
            stats = json.loads(args.syip_stats_file.read_text(encoding="utf-8"))
        else:
            layer = json.loads(fetch_bytes(f"{SYIP_FEATURESERVER_URL}/0?f=json"))
            stats = json.loads(fetch_bytes(syip_stats_url()))
        return parse_syip(layer, stats)

    def fetch_taxable_sales() -> dict:
        if args.taxable_sales_file:
            payload = json.loads(
                args.taxable_sales_file.read_text(encoding="utf-8")
            )
        else:
            payload = json.loads(fetch_bytes(TAXABLE_SALES_CKAN_URL))
        return parse_taxable_sales(payload)

    def fetch_bls() -> dict:
        probe = (
            (lambda url: args.bls_status)
            if args.bls_status is not None
            else fetch_status
        )
        return probe_next_year(
            metadata["bls_oews"]["year"], BLS_OEWS_URL_TEMPLATE, probe
        )

    def fetch_general_fund() -> dict:
        probe = (
            (lambda url: args.general_fund_status)
            if args.general_fund_status is not None
            else fetch_status
        )
        return probe_next_year(
            metadata["general_fund"]["fiscal_year"],
            ACFR_PAGE_URL_TEMPLATE,
            probe,
        )

    def fetch_regional_authorities() -> dict:
        urls = metadata["regional_authorities"]["probe_urls"]
        if args.regional_authorities_status is not None:
            statuses = {
                url: args.regional_authorities_status for url in urls
            }
        else:
            statuses = {url: fetch_status(url) for url in urls}
        return {"probe_statuses": statuses}

    def fetch_referenda() -> dict:
        urls = metadata["referenda_2026"]["probe_urls"]
        if args.referenda_status is not None:
            statuses = {url: args.referenda_status for url in urls}
        else:
            statuses = {url: fetch_status(url) for url in urls}
        return {"probe_statuses": statuses}

    def fetch_meals_lodging() -> dict:
        recorded = metadata["meals_lodging"]
        if args.meals_lodging_sha256 is not None:
            digest = args.meals_lodging_sha256
        else:
            digest = hashlib.sha256(
                fetch_bytes(recorded["tot_chart_url"])
            ).hexdigest()
        status = (
            args.cooper_status if args.cooper_status is not None
            else fetch_status(recorded["cooper_table_url"])
        )
        return {"tot_chart_sha256": digest, "cooper_status": status}

    def fetch_boundaries() -> dict:
        probe = (
            (lambda url: args.census_status)
            if args.census_status is not None
            else fetch_status
        )
        return probe_next_year(
            metadata["boundaries"]["year"],
            CENSUS_BOUNDARY_URL_TEMPLATE,
            probe,
        )

    exit_code, results = run_checks(
        metadata,
        {
            "schools": fetch_vdoe,
            "local_government": fetch_apa,
            "transportation": fetch_syip,
            "taxable_sales": fetch_taxable_sales,
            "general_fund": fetch_general_fund,
            "regional_authorities": fetch_regional_authorities,
            "referenda_2026": fetch_referenda,
            "meals_lodging": fetch_meals_lodging,
            "bls_oews": fetch_bls,
            "boundaries": fetch_boundaries,
        },
    )
    markdown = render_markdown(exit_code, results)
    if args.output_md:
        args.output_md.write_text(markdown, encoding="utf-8")
    if args.json:
        print(json.dumps({"exit_code": exit_code, "results": results}, indent=2))
    else:
        print(markdown, end="")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
