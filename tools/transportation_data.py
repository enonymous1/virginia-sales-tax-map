#!/usr/bin/env python3
"""Transportation-projects context dataset: load, render JSON.

data/transportation_projects.csv holds one aggregate row per
county-equivalent locality (all 133) and
data/transportation_top_projects.csv the eight largest projects by
current estimate per locality (fewer where a locality has fewer),
from the Virginia Department of Transportation (VDOT) Six-Year
Improvement Program (SYIP) approved-projects dataset for
FY2027-FY2032 (Commonwealth Transportation Board approved June
2026; program years begin July 1, 2026), retrieved December 10,
2026 from the ArcGIS FeatureServer behind data.virginia.gov
dataset "ste-vdot-syip-apprvd-sum". The point summary layer
(2,736 projects) and the line layer (2,583) were deduplicated by
UPC (universal project code), preferring the summary layer:
2,802 unique UPCs, 66 of them line-layer only. The raw project
rows are not committed; the aggregate + top-eight cap keeps the
repo and the website payload sane, and the full dataset stays at
the source links below.

Assignment is by the published JURISDICTION_DESC field, with two
documented translations: independent cities published bare
("Fairfax", "Richmond", "Roanoke") map to the city, not the
same-named county, and projects published under an incorporated
town (225 of them) map to the containing county-equivalent --
towns are part of their county for this map's 133 localities.
Three border towns (Belle Haven, Brodnax, Saint Paul; 5 projects)
are assigned to the first-listed county in Virginia Tax's town
table, so the other county is undercounted by those projects.
District-wide, multi-jurisdictional, statewide, and
HRT/WAT-DRPT projects (125) cannot be assigned to one locality
and are excluded from every locality total -- never silently
dropped: they are listed in UNMAPPED_JURISDICTIONS and in
docs/data-sources.md, so locality totals undercount work that
spans or serves multiple localities (the two largest projects in
the dataset, Transform66 and the HRBT expansion, are among
them). A project that physically crosses a locality line but is
published under one jurisdiction counts only there. Canceled
projects (36) are excluded from counts and totals and tallied
per locality in canceled_excluded_count.

Honesty rules: the SYIP is a plan -- programmed allocations, not
actuals or money spent (expenditures to date are carried
separately). Projects are funded from pooled sources --
Commonwealth Transportation Fund (which includes the 0.9%
state sales-tax share), federal funds, regional-authority
revenue (NVTA/HRTAC/CVTA where applicable), and local matches --
so no project is "paid by" a locality's sales tax, and the
locality totals must not be read as a return on its sales tax.
total_allocations is cumulative allocations to date plus
programmed (TOTAL_ALLOCATIONS_CURRENT; blank in the source for
121 projects, counted as $0, so it is a floor and can exceed the
current estimate after estimate revisions); syip_allocations is
the FY2027-FY2032 programmed slice (Y1_Y6_ALLOCATIONS; blank
for 41 projects, counted as $0). Regional-authority funding is
not a field in the dataset -- NVTA/HRTAC/CVTA appear only in a
handful of project descriptions -- so authority-funded projects
cannot be separated out.
"""

from __future__ import annotations

import csv
from pathlib import Path

from web_format import render_web_json

REPO_ROOT = Path(__file__).resolve().parent.parent
TRANSPORTATION_CSV_PATH = REPO_ROOT / "data" / "transportation_projects.csv"
TRANSPORTATION_TOP_CSV_PATH = (
    REPO_ROOT / "data" / "transportation_top_projects.csv"
)
TRANSPORTATION_JSON_PATH = REPO_ROOT / "data" / "transportation_projects.json"

SOURCE_URL = "https://syip.virginiadot.org/Pages/allProjects.aspx"
DATASET_URL = "https://data.virginia.gov/dataset/ste-vdot-syip-apprvd-sum"
FEATURESERVER_URL = (
    "https://services.arcgis.com/p5v98VHDX9Atv3l7/arcgis/rest/"
    "services/SYIP_Approved_Projects/FeatureServer"
)
SYIP_FIRST_YEAR = 2027
SYIP_LAST_YEAR = 2032
RETRIEVED_AT = "2026-12-10"
TOP_PROJECTS_PER_LOCALITY = 8

# Universe accounting for the retrieved dataset (guard-tested
# against the CSVs): summary + line layers deduplicated by UPC.
RETRIEVED_UNIQUE_UPCS = 2802
SUMMARY_LAYER_PROJECTS = 2736
LINE_ONLY_PROJECTS = 66
CANCELED_EXCLUDED = 36
TOWN_PROJECTS = 225
MAPPED_PROJECTS = 2641

# Jurisdiction values that cannot be assigned to one of the 133
# localities, with project counts in the retrieved dataset.
UNMAPPED_JURISDICTIONS = {'Bristol District-wide': 2,
 'Culpeper District-wide': 3,
 'Fredericksburg District-wide': 10,
 'HRT - DRPT': 3,
 'Hampton Roads District-wide': 7,
 'Lynchburg District-wide': 14,
 'Multi-jurisdictional: Bristol MPO': 1,
 'Multi-jurisdictional: Charlottesville MPO': 3,
 'Multi-jurisdictional: Danville MPO': 1,
 'Multi-jurisdictional: Fredericksbug MPO': 4,
 'Multi-jurisdictional: Hampton Roads MPO': 10,
 'Multi-jurisdictional: Kingsport MPO': 1,
 'Multi-jurisdictional: Lynchburg MPO': 1,
 'Multi-jurisdictional: Northern Virginia MPO': 3,
 'Multi-jurisdictional: Richmond MPO': 3,
 'Multi-jurisdictional: Tri-Cities MPO': 1,
 'Northern Virginia District-wide': 10,
 'Richmond District-wide': 38,
 'Salem District-wide': 1,
 'Statewide': 4,
 'Staunton District-wide': 4,
 'WAT - DRPT': 1}

# Published jurisdiction -> slug where the value is not simply a
# locality name, "X County", or "X City": bare independent-city
# names, the King & Queen spelling variant, and incorporated
# towns mapped to their containing county-equivalent.
EXPLICIT_JURISDICTION_SLUGS = {'Abingdon': 'washington-county',
 'Alberta': 'brunswick-county',
 'Altavista': 'campbell-county',
 'Appalachia': 'wise-county',
 'Ashland': 'hanover-county',
 'Bedford': 'bedford-county',
 'Belle Haven': 'accomack-county',
 'Berryville': 'clarke-county',
 'Big Stone Gap': 'wise-county',
 'Blacksburg': 'montgomery-county',
 'Blackstone': 'nottoway-county',
 'Bluefield': 'tazewell-county',
 'Bridgewater': 'rockingham-county',
 'Broadway': 'rockingham-county',
 'Brodnax': 'brunswick-county',
 'Burkeville': 'nottoway-county',
 'Cape Charles': 'northampton-county',
 'Charlotte C.H.': 'charlotte-county',
 'Christiansburg': 'montgomery-county',
 'Clarksville': 'mecklenburg-county',
 'Clifton Forge': 'alleghany-county',
 'Colonial Beach': 'westmoreland-county',
 'Culpeper': 'culpeper-county',
 'Dillwyn': 'buckingham-county',
 'Dumfries': 'prince-william-county',
 'Elkton': 'rockingham-county',
 'Fairfax': 'fairfax-city',
 'Farmville': 'prince-edward-county',
 'Floyd': 'floyd-county',
 'Fries': 'grayson-county',
 'Front Royal': 'warren-county',
 'Gate City': 'scott-county',
 'Glasgow': 'rockbridge-county',
 'Gordonsville': 'orange-county',
 'Grundy': 'buchanan-county',
 'Herndon': 'fairfax-county',
 'Hillsboro': 'loudoun-county',
 'Hillsville': 'carroll-county',
 'King & Queen County': 'king-and-queen-county',
 'Lawrenceville': 'brunswick-county',
 'Lebanon': 'russell-county',
 'Leesburg': 'loudoun-county',
 'Louisa': 'louisa-county',
 'Lovettsville': 'loudoun-county',
 'Luray': 'page-county',
 'Marion': 'smyth-county',
 'Mt. Jackson': 'shenandoah-county',
 'Nickelsville': 'scott-county',
 'Occoquan': 'prince-william-county',
 'Orange': 'orange-county',
 'Pearisburg': 'giles-county',
 'Pulaski': 'pulaski-county',
 'Purcellville': 'loudoun-county',
 'Remington': 'fauquier-county',
 'Richlands': 'tazewell-county',
 'Richmond': 'richmond-city',
 'Roanoke': 'roanoke-city',
 'Round Hill': 'loudoun-county',
 'Rural Retreat': 'wythe-county',
 'Saint Paul': 'wise-county',
 'Smithfield': 'isle-of-wight-county',
 'South Boston': 'halifax-county',
 'South Hill': 'mecklenburg-county',
 'Strasburg': 'shenandoah-county',
 'Surry': 'surry-county',
 'Tazewell': 'tazewell-county',
 'Timberville': 'rockingham-county',
 'Vienna': 'fairfax-county',
 'Vinton': 'roanoke-county',
 'Warrenton': 'fauquier-county',
 'Warsaw': 'richmond-county',
 'Weber City': 'scott-county',
 'Wise': 'wise-county',
 'Woodstock': 'shenandoah-county',
 'Wytheville': 'wythe-county'}


NUMERIC_FIELDS = (
    "project_count",
    "town_project_count",
    "canceled_excluded_count",
    "total_estimate",
    "estimate_pe",
    "estimate_rw",
    "estimate_cn",
    "total_allocations",
    "syip_allocations",
    "total_expenditures",
)
TOP_NUMERIC_FIELDS = (
    "rank",
    "upc",
    "estimate",
    "allocations",
    "syip_allocations",
    "expenditures",
)
# Fields carried into the website JSON for each top project; the
# CSV keeps the fuller record (scope, district, phase dates).
TOP_JSON_FIELDS = (
    "rank",
    "upc",
    "jurisdiction_desc",
    "description",
    "route",
    "status",
    "estimate",
    "allocations",
    "syip_allocations",
)


def slug_for_jurisdiction(jurisdiction: str, locality_slugs: dict) -> str | None:
    """Map a published JURISDICTION_DESC to a locality slug.

    locality_slugs maps display name ("Spotsylvania County") to
    slug. Returns None for district-wide / multi-jurisdictional /
    statewide values, which belong to no single locality.
    """
    if jurisdiction in EXPLICIT_JURISDICTION_SLUGS:
        return EXPLICIT_JURISDICTION_SLUGS[jurisdiction]
    for candidate in (
        jurisdiction,
        f"{jurisdiction} County",
        f"{jurisdiction} City",
    ):
        if candidate in locality_slugs:
            return locality_slugs[candidate]
    return None


def load_transportation_rows(
    csv_path: Path = TRANSPORTATION_CSV_PATH,
) -> list[dict]:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["syip_first_year"] = int(row["syip_first_year"])
        row["syip_last_year"] = int(row["syip_last_year"])
        for field in NUMERIC_FIELDS:
            row[field] = int(row[field])
    rows.sort(key=lambda r: r["locality"])
    return rows


def load_top_project_rows(
    csv_path: Path = TRANSPORTATION_TOP_CSV_PATH,
) -> list[dict]:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        for field in TOP_NUMERIC_FIELDS:
            row[field] = int(row[field])
    rows.sort(key=lambda r: (r["slug"], r["rank"]))
    return rows


def render_transportation_json(rows: list[dict], top_rows: list[dict]) -> str:
    top_by_slug: dict[str, list[dict]] = {}
    for row in top_rows:
        top_by_slug.setdefault(row["slug"], []).append(
            {field: row[field] for field in TOP_JSON_FIELDS}
        )
    localities = {}
    for row in sorted(rows, key=lambda r: r["slug"]):
        entry = dict(row)
        entry["top_projects"] = top_by_slug.get(row["slug"], [])
        localities[row["slug"]] = entry
    payload = {
        "description": (
            "Transportation projects programmed in each Virginia "
            "locality under the VDOT Six-Year Improvement Program "
            "(SYIP) FY2027-FY2032 approved-projects dataset: "
            "project count, current cost estimates by phase, "
            "cumulative allocations, FY2027-FY2032 programmed "
            "allocations, expenditures to date, and the eight "
            "largest projects by estimate. Generated from "
            "data/transportation_projects.csv and "
            "data/transportation_top_projects.csv by "
            "tools/build_data.py; do not edit. The SYIP is a plan "
            "(programmed allocations, not actuals), funded from "
            "pooled Commonwealth Transportation Fund, federal, "
            "regional, and local sources; no project is paid by "
            "a locality's sales tax. District-wide, "
            "multi-jurisdictional, and statewide projects are "
            "not assigned to any locality (see "
            "unmapped_jurisdictions), and canceled projects are "
            "excluded."
        ),
        "source": (
            "Virginia Department of Transportation, Six-Year "
            "Improvement Program FY2027-FY2032 approved projects "
            "(data.virginia.gov dataset ste-vdot-syip-apprvd-sum; "
            "point summary + line layers deduplicated by UPC)"
        ),
        "source_url": SOURCE_URL,
        "dataset_url": DATASET_URL,
        "featureserver_url": FEATURESERVER_URL,
        "syip_first_year": SYIP_FIRST_YEAR,
        "syip_last_year": SYIP_LAST_YEAR,
        "retrieved_at": RETRIEVED_AT,
        "retrieved_unique_upcs": RETRIEVED_UNIQUE_UPCS,
        "canceled_excluded": CANCELED_EXCLUDED,
        "mapped_projects": MAPPED_PROJECTS,
        "unmapped_jurisdictions": UNMAPPED_JURISDICTIONS,
        "top_projects_per_locality": TOP_PROJECTS_PER_LOCALITY,
        "localities": localities,
    }
    return render_web_json(payload)
