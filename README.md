# Virginia Sales Tax Map

[![CI](https://github.com/enonymous1/virginia-sales-tax-map/actions/workflows/ci.yml/badge.svg)](https://github.com/enonymous1/virginia-sales-tax-map/actions/workflows/ci.yml)
[![Pages](https://github.com/enonymous1/virginia-sales-tax-map/actions/workflows/pages.yml/badge.svg)](https://github.com/enonymous1/virginia-sales-tax-map/actions/workflows/pages.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An interactive choropleth map of Virginia's general retail sales and use
tax rates for all **133 localities** — 95 counties and 38 independent
cities — colorized by combined rate, with the rate-component breakdown
and definitions for every locality, plus where the money goes:
what each locality received, its schools and local-government
spending, programmed transportation projects, and reported taxable
sales, with compare-two and validated open datasets.

**Live demo:** https://enonymous1.github.io/virginia-sales-tax-map/

![Virginia Sales Tax Map, desktop dark theme, Spotsylvania County selected with its detail strip](screenshots/desktop-dark.png)

![Desktop light theme, Spotsylvania County selected](screenshots/desktop-light.png)

<p align="center">
  <img src="screenshots/mobile-dark-light.png" alt="Mobile dark theme (left) and mobile light theme (right), side by side" width="640">
</p>

![Compare two localities, desktop dark theme: Spotsylvania County vs York County side-by-side table with a Difference column](screenshots/compare-dark.png)

## Why

Virginia Tax publishes an official
[address lookup](https://www.tax.virginia.gov/sales-tax-rate-and-locality-code-lookup),
but there was no clean statewide view of how the four combined rates —
**5.3%** (94 localities), **6.0%** (28), **6.3%** (8), and **7.0%** (3) —
are distributed, or how each one is built from state, local, regional,
and additional components. This map fills that gap, with the underlying
dataset published alongside it — and then follows the money: what each
locality received, what its schools and local government spend,
which transportation projects are programmed there, and how much
taxable sales dealers report there.

```mermaid
xychart-beta
    title "Localities by combined general rate"
    x-axis ["5.3%", "6.0%", "6.3%", "7.0%"]
    y-axis "Localities" 0 --> 100
    bar [94, 28, 8, 3]
```

## Features

- Choropleth of every county and independent city from Census Bureau
  cartographic boundaries (shoreline-clipped, so Chesapeake Bay and the
  Eastern Shore render correctly), simplified for the web. Legend with
  tier counts; highlight chips (Northern Virginia, Central Virginia,
  Hampton Roads, Historic Triangle, additional-local-tax localities,
  general rate) that dim the rest, zoom, and announce the count.
- Find a locality two ways, kept in sync: click/tap the map or a
  custom search combobox (full-width, multicolumn menu on wider
  viewports; filter-as-you-type with rate chips, clear button, full
  keyboard support). Shareable
  `?locality=spotsylvania-county` deep links (a bad slug shows a
  notice instead of failing silently).
- Compare two localities side by side from the detail strip's
  Compare button: rate and stacked components, tax on $100,
  received dollars (latest year + five-year total), school
  counters and per-pupil figures, school capital + debt (locality
  books, per pupil, and cumulative additional-1% collections where
  levied), local-government spending, and
  programmed transportation projects, and reported taxable sales —
  with a Difference column,
  swap/clear controls, and both localities outlined on the map
  (solid vs dashed blue). Shareable as
  `?locality=spotsylvania-county&compare=york-county`.
- Map navigation that does not trap the page: plain wheel and
  one-finger touch scroll past it; Ctrl/Cmd+wheel, pinch, drag, and
  the +/− buttons pan and zoom, so tiny independent cities stay
  reachable.
- A horizontal detail strip under the map for the selected locality:
  stacked rate-component breakdown, tax on a $100 purchase, the 1%
  grocery/hygiene rate, "What [locality] received" (FY2025 education
  return + local option, FY2021–FY2025 history dialog; Virginia Tax
  annual report Table 4.3), and school / local-services /
  transportation / taxable-sales counters. Six dialogs go deeper:
  - **Schools & spending** (VDOE FY2025 + NCES): counters, per-pupil
    funding sources, spending by function, an illustrative
    allocation of the education return, and a payroll estimate —
    positions × average pay by role, instructional roles at the
    division's own VDOE Table 19 salaries and
    transportation/operations trades at BLS OEWS Virginia statewide
    wages, each row labeled, base pay before benefits, reconciled
    against total disbursements. A capital & debt section shows
    FY2025 school capital + debt two ways, never summed: locality
    books (APA education capital $2.221B + debt service $1.431B
    across 123 reporting localities, headline per pupil for a
    locality's own division) beside division books (VDOE facilities
    $1.919B + division-paid debt $748.9M across 130 of 131
    divisions; 46 divisions report zero debt because the locality
    pays it directly) — lumpy, a one-year snapshot. The eight
    additional-1%-school-tax localities also get a profile:
    referendum, expiry, projects, and cumulative collections
    through FY2025 ($119.7M together; exact FY2025 by locality is
    not open data except Pittsylvania County's dashboard figure).
  - **Local government** (APA Comparative Report FY2025 amended):
    revenue by source, spending mix by function, and an
    illustrative, pooled-not-earmarked allocation of the
    local-option 1% (10 not-yet-reported localities shown as
    unavailable, never estimated).
  - **Transportation projects** (VDOT Six-Year Improvement Program
    FY2027–FY2032): projects assigned to the locality, programmed
    allocations, and the eight largest projects — a plan funded
    from pooled sources, not actuals and not paid by the locality's
    sales tax. The 31 regional-authority member localities also
    get an authority section (FY2025): HRTAC (14 localities,
    $200.783M sales tax, $499.7M debt-financed project
    expenditures, RD554), NVTA (9, 70/30, $360.041M, per-locality
    30% distributions $0.660M–$54.776M, RD856 + NoVA Gateway's
    ~406 manually maintained entries), CVTA (8 + Town of Ashland,
    35/50/15, $169.851M, distributions $114.353M / GRTC $34.306M /
    regional $35.876M / ~$341.9M carried forward, APA audit
    22902; per-locality splits not in the audit, never estimated),
    and the Historic Triangle card (3, 50/50, $30.247M; Tourism
    Council revenue $17.145M, marketing $11.125M, RD963; no
    per-locality split published). Each shows a sales-vs-other-
    revenue split bar and largest projects (authority portion vs
    total/status/UPC), labeled do-not-add against the SYIP totals
    (authority money is inside the pooled allocations). An
    expended-to-date section (snapshot December 11, 2026, same
    SYIP service edition) shows cumulative expended across the
    locality's mapped, currently listed SYIP capital projects
    ($10.01B mapped; $3.08B unmapped excluded) and the eight
    largest by expended dollars with same-row PE/RW/CN
    expended/estimate, allocations, and % of estimate — a living
    snapshot (completed/waiting-closure projects drop out of
    later cycles, cumulatives can fall), no annual or fund-source
    split, mixed pooled funds not sales tax, allocations neither
    cash nor estimate, maintenance outside the SYIP capital
    program. General Assembly coded actuals were researched and
    not built (69.9% uncoded; no choropleth/rank/ratio).
  - **Follow $100**: the tax on a $100 purchase traced through its
    components to their destinations (Sankey-style diagram plus a
    text table; statutory splits exact, pooled destinations
    illustrative).
  - **Taxable sales** (Virginia Tax annual workbooks CY2022–CY2025
    via data.virginia.gov): reported taxable sales trend, rank of
    133, dealers, per resident, and the eight largest dealer
    business classifications — with the caveat that dealer-reported
    sales do not reconcile with local-option distributions
    (distributions imply a larger base; remote/use-tax sales are
    under-captured), so they do not multiply out to the
    local-option dollars.
  - **History FY21–25**: five years of received dollars.
  - **State General Fund FY2025** (from "How each rate is built"
    or the 2.025% state card):
    audited expenditures by function ($34.10B, Department of
    Accounts ACFR) and preliminary cash-basis service areas
    ($34.03B, Comptroller RD451), each with share bars against its
    own stated denominator and an illustrative pro-rata spread of
    the ≈$3.25B sales-tax slice (about 9.5% of audited spending)
    — pooled, never traced to a program.
- November 2026 additional-tax referenda tracker: pattern+color
  map layer (passed-adopted / pending / unknown / failed /
  scheduled / none), tracker table, timeline, and per-locality
  detail — 47 voted Nov 3, 2026, 15 passed / 32 failed certified
  Dec 7, 5 ordinances adopted / 5 pending / 5 unknown as of
  Dec 11, none collecting, Virginia Tax 2027 dates unpublished,
  120-day vs calendar-quarter conflict labeled unresolved.
  Authorized ≠ adopted ≠ collecting; current-rate choropleth
  unchanged.
- Meals + lodging stacking: per-locality detail rows and a
  $50 meal / $150 night calculator (sales + meals, sales +
  TOT-local + TOT-regional + flat bed tax, additive, flat never
  folded into a percentage), plus a panel with worked examples
  (Spotsylvania $55.65 / $174.45, Fairfax County $55.00 / $172.50,
  York $56.50 / $170.00). Lodging reported for all 133 localities
  (Virginia Tax TOT chart, updated Jul 28, 2026; 9 explicit zeros,
  range 0–15%); meals for 82 of 133 (Weldon Cooper 2025 plus five
  locality-verified overrides; 51 blank = not reported, never
  zero; range 0–10%). County meals capped at 6%, county TOT
  uncapped with a 2–5% tourism earmark, regional TOT 3% Northern
  Virginia / 1% six Hampton Roads district cities (not the sales
  region), town overlay noted, platforms collect TOT since
  Oct 2022.
- Page organization: header-integrated sticky section nav
  (title · Map · How rates work · Referenda · Meals + lodging ·
  Definitions · Sources · theme in one bar; on mobile only the
  nav row stays pinned, horizontal-scroll, scrollspy via
  IntersectionObserver; tagline/freshness intro scrolls away),
  core explanation before the folded reference panels, General
  Fund + Follow $100 entry points in "How each rate is built",
  and detail dialog buttons grouped Money / Locality.
- Plain-language definitions in expandable accordion sections — what
  the tax applies to, who sets and enforces each component, and where
  the money goes (including the split inside the state 4.3% and
  FY2021–FY2025 dollar history) — plus scope notes, the 2027
  voter-approved local-option caveat, and cited sources.
  Rate-breakdown components are pill buttons opening an explanation
  dialog. Longer version: [docs/definitions.md](docs/definitions.md).
- Accessibility as a feature, audited as a first-time visitor:
  skip links past the map, the map as one tab stop (roving tabindex,
  arrows/Home/End/PageUp/PageDown, Enter selects), focus that follows
  selection to the detail heading, live-region announcements, sticky
  dialog headers with focus trap and return, 40px+ touch targets,
  reduced-motion support, and rates always in text, never color
  alone. Axe-core reported 0 violations across desktop/mobile ×
  dark/light, dialogs included, on 2026-12-11 (manual check,
  not CI).
- Light/Dark/Auto theme picker (single icon button —
  sun/moon/half-circle — with icon + label dropdown, keyboard menu
  pattern) — Auto by default, follows the OS live; the stored value
  is the mode, not the resolved theme. Themed scrollbars throughout.
- No analytics, no tracking, no external requests beyond the site's
  own data files. Vanilla HTML/CSS/JS; Python standard library
  tooling.

## Data

| File | What it is |
| --- | --- |
| [`data/rates.csv`](data/rates.csv) | Canonical dataset: locality, type, FIPS/locality code, slug, region, combined + component rates, grocery rate, effective/checked dates, source URL |
| [`data/rates.json`](data/rates.json) | Generated from the CSV for the website (do not hand-edit) |
| [`data/fiscal_history.csv`](data/fiscal_history.csv) | Canonical dollar history FY2021–FY2025: net collections by component (Virginia Tax annual reports, Tables 4.1/4.3) with derived General Fund/K-12 columns and per-row source URLs |
| [`data/fiscal_history.json`](data/fiscal_history.json) | Generated from the fiscal CSV for the website's dollar cards (do not hand-edit) |
| [`data/locality_distributions.csv`](data/locality_distributions.csv) | Per-locality education return + local option distributions, FY2021–FY2025 (133 localities/year) |
| [`data/locality_distributions.json`](data/locality_distributions.json) | Generated from the distributions CSV for the history dialog, loaded lazily on open (do not hand-edit) |
| [`data/school_divisions.csv`](data/school_divisions.csv) | FY2025 school-division context: counters, per-pupil funding sources, spending by function, positions and average salaries by role for the payroll estimate (VDOE Superintendent's Annual Report incl. full Table 19; NCES CCD school counts; VDOE meal eligibility; BLS OEWS Virginia wages for trades roles) |
| [`data/locality_schools.csv`](data/locality_schools.csv) | Crosswalk from all 133 localities to the school division serving them, joint divisions explicit |
| [`data/school_context.json`](data/school_context.json) | Generated from the school CSVs for the schools dialog, loaded lazily on open (do not hand-edit) |
| [`data/local_government.csv`](data/local_government.csv) | FY2025 local-government context for all 133 localities: revenue by source and spending by function incl. capital projects and debt service (APA Comparative Report, FY2025 amended; 10 not-yet-reported localities blank, never estimated) |
| [`data/local_government.json`](data/local_government.json) | Generated from the local-government CSV for the local-government dialog, loaded lazily on open (do not hand-edit) |
| [`data/school_capital.csv`](data/school_capital.csv) | FY2025 school capital + debt for all 133 localities, two views never summed: APA locality-books education capital/debt (123 reported, 10 blank) and VDOE division-books facilities/division-paid debt (130 of 131 divisions, 46 zero-debt), plus additional-1%-school-tax profiles for the eight levying localities (referendum/expiry/projects, cumulative through FY2025 $119,686,128; exact FY2025 only Pittsylvania, county dashboard) |
| [`data/school_capital.json`](data/school_capital.json) | Generated from the school-capital CSV for the schools dialog, loaded lazily on open (do not hand-edit) |
| [`data/transportation_projects.csv`](data/transportation_projects.csv) | SYIP FY2027–FY2032 transportation aggregates for all 133 localities: project count, estimate by phase, cumulative + FY27–32 programmed allocations, expenditures (VDOT approved-projects dataset, retrieved 2026-12-10; district-wide/multi/statewide projects unassigned, canceled excluded) |
| [`data/transportation_top_projects.csv`](data/transportation_top_projects.csv) | Eight largest SYIP projects by current estimate per locality (929 rows; raw 2,802 project rows not committed) |
| [`data/transportation_projects.json`](data/transportation_projects.json) | Generated from the transportation CSVs for the transportation dialog, loaded lazily on open (do not hand-edit) |
| [`data/transportation_expended_top_projects.csv`](data/transportation_expended_top_projects.csv) | Eight largest SYIP capital projects by expended to date per locality (929 rows, snapshot 2026-12-11, same service edition as above): TOTAL_EXPEND with same-row PE/RW/CN expended sums, PE/RW/CN + total estimate, cumulative/SYIP allocations (blank = not published, never $0); locality cumulative mapped expended $10,011,007,639, unmapped $3,075,008,037 excluded; living snapshot — completed/waiting-closure projects drop out of later cycles |
| [`data/transportation_expended.json`](data/transportation_expended.json) | Generated from the aggregate + expended CSVs for the transportation dialog's expended section, loaded lazily on open (do not hand-edit) |
| [`data/regional_authorities.csv`](data/regional_authorities.csv) | FY2025 regional authorities (HRTAC/NVTA/CVTA/Historic Triangle): split, Virginia Tax sales-tax headline, authority total/other revenue, distributions/program spending/carry-forward, sources (RD554/RD856/APA 22902/RD963) |
| [`data/regional_authority_members.csv`](data/regional_authority_members.csv) | 35 membership rows resolving 31 distinct map localities (CVTA incl. Town of Ashland); per-locality FY2025 distributions only where sourced (NVTA), blank for CVTA/Historic Triangle |
| [`data/regional_authority_projects.csv`](data/regional_authority_projects.csv) | Largest authority projects: authority portion vs total cost (where stated), status, UPC |
| [`data/referenda_2026.csv`](data/referenda_2026.csv) | Nov 2026 additional-tax referenda tracker as of 2026-12-11: 47 voted (15 passed / 32 failed, certified ELECT votes + yes %), ordinance status (5 adopted / 5 pending / 5 unknown), effective-date claims labeled unresolved, collecting = no everywhere, plus Washington County scheduled 2027-04-06 |
| [`data/referenda_2026.json`](data/referenda_2026.json) | Generated from the referenda CSV for the map layer/tracker table, loaded lazily (do not hand-edit) |
| [`data/meals_lodging.csv`](data/meals_lodging.csv) | Meals + lodging stacking as of 2026-12-11: meals rate/reported/source (82 reported, 51 blank = not reported, never zero; Weldon Cooper 2025 + five locality overrides), TOT chart/local/regional rates with chart-includes-regional flag (all 133 reported, Virginia Tax TOT chart updated 2026-07-28), flat bed tax per night kept separate, effective meal/lodging rates, conditional notes (Richmond TID +2%, Sandbridge 10.5%) |
| [`data/meals_lodging.json`](data/meals_lodging.json) | Generated from the meals+lodging CSV for the detail calculator, loaded lazily on selection (do not hand-edit) |
| [`data/regional_authorities.json`](data/regional_authorities.json) | Generated from the regional-authority CSVs for the transportation dialog, loaded lazily on open (do not hand-edit) |
| [`data/taxable_sales.csv`](data/taxable_sales.csv) | Reported taxable sales per locality, CY2022–CY2025, with dealers and rank of 133 (Virginia Tax annual workbooks via data.virginia.gov; dealer-reported, does not reconcile with local-option distributions — see dialog caveat) |
| [`data/taxable_sales_top_categories.csv`](data/taxable_sales_top_categories.csv) | Eight largest dealer NAICS business classifications per locality, CY2025 (1,064 rows) |
| [`data/taxable_sales.json`](data/taxable_sales.json) | Generated from the taxable-sales CSVs for the taxable-sales dialog, loaded lazily on open (do not hand-edit) |
| [`data/virginia-localities.geojson`](data/virginia-localities.geojson) | Canonical simplified locality boundaries (download; joined to rates on FIPS/GEOID) |
| [`data/map_paths.json`](data/map_paths.json) | Generated precomputed SVG paths + bounding boxes the map actually draws, derived from the GeoJSON (do not hand-edit) |
| [`data/detail_summary.json`](data/detail_summary.json) | Generated compact detail-strip counters for all 133 localities (latest received dollars, school/local-government/transportation/taxable-sales lines); the full layer JSONs above load lazily when a dialog opens (do not hand-edit) |
| [`data/general_fund.csv`](data/general_fund.csv) | State General Fund FY2025 actuals: audited expenditures by function (DOA ACFR, $34,099,267,000), preliminary cash-basis service areas (Comptroller RD451, $34,025,179,000), and context (sales-tax slice, income tax, transfers, rebate commitment) with per-row source/basis |
| [`data/general_fund.json`](data/general_fund.json) | Generated from the General Fund CSV for the General Fund dialog, loaded lazily on open (do not hand-edit) |
| [`data/source_metadata.json`](data/source_metadata.json) | Recorded vintages of the annual context layers (schools, school capital, local government, transportation, regional authorities, Nov 2026 referenda, meals + lodging, taxable sales, state General Fund, BLS OEWS wages, Census boundaries); the monthly data watcher diffs live sources against it |

The CSVs and GeoJSON are the canonical open-data downloads. The
generated JSON the website fetches is columnar (`{columns, rows}`
tables with string dictionaries, minified; `tools/web_format.py`)
and the map draws precomputed SVG paths instead of projecting the
GeoJSON in the browser — same figures and geometry, ~112 KB gzip
first load instead of ~159 KB. The tabular generated JSON
carries a `format` note; `map_paths.json` is described in its
`description`, and `source_metadata.json` is hand-maintained.
Generated files are guard-tested against the canonical sources.

Dollar figures are from Virginia Tax annual reports FY2021–FY2025
(Tables 4.1/4.3); the state-split cards show the five-year history.
Rates are from the Virginia Department of Taxation
([Retail Sales and Use Tax](https://www.tax.virginia.gov/retail-sales-and-use-tax)),
checked **December 9, 2026**. Boundaries are from the U.S. Census Bureau
Cartographic Boundary Files 2025 (`cb_2025_us_county_500k`). Full
provenance, licensing, and schema: [docs/data-sources.md](docs/data-sources.md).

> This is an unofficial reference visualization, not tax advice and not
> affiliated with Virginia Tax or the Census Bureau. Verify the rate for
> a specific transaction with Virginia Tax's official lookup.

## How it fits together

Canonical CSVs are the source of truth; JSON is generated, never
hand-edited. Four scheduled checkers watch the upstream sources and
open a single tracking issue when something moves — they never edit
figures themselves, so every published number is human-verified.

```mermaid
flowchart LR
    subgraph sources["Official sources"]
        VT["Virginia Tax<br/>rates + annual reports"]
        VDOE["VDOE / NCES / BLS<br/>schools + payroll"]
        APA["APA Comparative Report<br/>local government"]
        VDOT["VDOT SYIP<br/>transportation"]
        VTAX["Virginia Tax taxable sales<br/>by locality (CKAN)"]
        DOA["DOA ACFR + Comptroller<br/>state General Fund"]
        CENSUS["Census cartographic<br/>boundaries"]
    end
    subgraph tools["tools/ (Python stdlib)"]
        BUILD["build_data.py<br/>build_boundaries.py"]
        VALIDATE["validate_data.py<br/>joins, sums, tiers"]
    end
    subgraph data["data/"]
        CSV["Canonical CSVs<br/>+ source_metadata.json"]
        JSON["Generated columnar JSON<br/>+ map paths (GeoJSON canonical)"]
    end
    SITE["Static site<br/>index.html + assets/"]
    PAGES["GitHub Pages<br/>validate → build → deploy"]
    subgraph checkers["Scheduled checkers (issue-only)"]
        RATES["Rates: weekly"]
        FISCAL["Fiscal: monthly Nov–Feb"]
        ANNUAL["Annual layers: monthly"]
        LINKS["Links: monthly"]
    end
    VT --> CSV
    VDOE --> CSV
    APA --> CSV
    VDOT --> CSV
    VTAX --> CSV
    DOA --> CSV
    CENSUS --> BUILD
    CSV --> BUILD --> JSON
    CSV --> VALIDATE
    JSON --> VALIDATE
    JSON --> SITE --> PAGES
    RATES -. "diff vs rates.csv" .-> VT
    FISCAL -. "new annual report?" .-> VT
    ANNUAL -. "newer vintage?" .-> VDOE
    ANNUAL -.-> APA
    ANNUAL -.-> VDOT
    ANNUAL -.-> VTAX
    ANNUAL -.-> DOA
```

## Run locally

The map loads its data with `fetch`, so serve the folder over HTTP
(opening `index.html` as a file will not load the data):

```
python3 tools/serve.py
```

That prints a local URL (default port 8765; if taken, the next free port
is used and printed — nothing is killed). No dependencies to install.

## Development

Dev tools only (pytest + ruff); the site and `tools/` scripts are
dependency-free:

```
python -m pip install -r requirements-dev.txt
python3 tools/validate_data.py
python3 tools/build_data.py --check
python -m ruff check --no-cache .
python -m pytest
node --check assets/app.js
```

The test suite guards the dataset and the site: exactly 133
localities, 95/38 county/city split, tier counts 94/28/8/3,
components summing to the combined rate, a 1:1 boundary join,
generated-data sync, fiscal/school/local-government/transportation/taxable-sales/
General Fund joins and reconciliation (function/service-area sums
to the ACFR/RD451 totals, slice share) (including the payroll estimate's tiers and
remainder), checker parsers against synthetic fixtures, and
site-shape rules (theme picker, external links in new tabs, no
analytics or external assets, split Pages jobs), the visible
"Rates checked" date matching `data/rates.csv` and staying under
120 days old, and a 118 KB gzip budget for the first-load payload
with the full layer datasets kept lazy.

A weekly GitHub Actions workflow watches Virginia Tax's published rate
table for changes (especially the 2027 voter-approved local-option
taxes) and opens a tracking issue if anything moves; it never edits
rates itself. Updating rates is a data edit plus a test run — see
[docs/updating-rates.md](docs/updating-rates.md). A second workflow
checks monthly (November–February) for a new Virginia Tax annual
report, parses its Tables 4.1/4.3, and opens a tracking issue with
the proposed fiscal-history row; it never edits figures itself — see
[docs/updating-fiscal-data.md](docs/updating-fiscal-data.md). A
third workflow checks monthly for newer vintages of the annual
context layers (VDOE schools with NCES/nutrition sub-checks, APA
local government, VDOT SYIP transportation, Virginia Tax taxable
sales, state General Fund ACFR, BLS OEWS payroll wages, Census
boundaries) against
`data/source_metadata.json` and opens a tracking issue with the
refresh checklist; it never edits figures itself — see
[docs/updating-data.md](docs/updating-data.md). A fourth workflow
checks monthly (17th) every external link in the page,
README, and docs for rot; bot-blocked hosts (doe.virginia.gov,
data.virginia.gov, bls.gov) are verify-by-hand, not breakage —
see [docs/workflows.md](docs/workflows.md).
Workflows (CI, split validate/build/deploy Pages, tag releases) are
documented in [docs/workflows.md](docs/workflows.md). Contributions
welcome — see [CONTRIBUTING.md](CONTRIBUTING.md); security reports
go through [SECURITY.md](SECURITY.md).

## License

Code and documentation are [MIT](LICENSE). Source data remains
subject to each publisher's terms (Census boundary data is not
copyrighted and is used with acknowledgment to the U.S. Census
Bureau; rates and fiscal figures are factual data published by
Virginia Tax; school, local-government, transportation, taxable-
sales, General Fund, and wage figures are published by VDOE/NCES,
the Auditor of Public Accounts, VDOT, Virginia Tax, the
Department of Accounts/Comptroller, and BLS respectively). No
additional license is granted for the compiled datasets beyond
the publishers' terms — see
[docs/data-sources.md](docs/data-sources.md) for details.
