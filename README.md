# Virginia Sales Tax Map

[![CI](https://github.com/enonymous1/virginia-sales-tax-map/actions/workflows/ci.yml/badge.svg)](https://github.com/enonymous1/virginia-sales-tax-map/actions/workflows/ci.yml)
[![Pages](https://github.com/enonymous1/virginia-sales-tax-map/actions/workflows/pages.yml/badge.svg)](https://github.com/enonymous1/virginia-sales-tax-map/actions/workflows/pages.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An interactive choropleth map of Virginia's general retail sales and use
tax rates for all **133 localities** — 95 counties and 38 independent
cities — colorized by combined rate, with the rate-component breakdown
and definitions for every locality.

**Live demo:** https://enonymous1.github.io/virginia-sales-tax-map/

![Virginia Sales Tax Map, desktop dark theme](screenshots/desktop-dark.png)

| Desktop light | Mobile dark |
| --- | --- |
| ![Desktop light theme](screenshots/desktop-light.png) | ![Mobile dark theme](screenshots/mobile-dark.png) |

## Why

Virginia Tax publishes an official
[address lookup](https://www.tax.virginia.gov/sales-tax-rate-and-locality-code-lookup),
but there was no clean statewide view of how the four combined rates —
**5.3%** (94 localities), **6.0%** (28), **6.3%** (8), and **7.0%** (3) —
are distributed, or how each one is built from state, local, regional,
and additional components. This map fills that gap, with the underlying
dataset published alongside it.

## Features

- Choropleth of every county and independent city from Census Bureau
  cartographic boundaries (shoreline-clipped, so Chesapeake Bay and the
  Eastern Shore render correctly), simplified for the web.
- Legend with tier counts; region chips (Northern Virginia, Central
  Virginia, Hampton Roads, Historic Triangle, additional-local-tax
  localities) that highlight and zoom.
- Hover tooltips; click/tap/keyboard selection; pan and zoom so tiny
  independent cities stay reachable; name search and a filterable A–Z
  index of all 133 localities.
- Detail panel with stacked component breakdown, tax on a $100 purchase,
  the 1% grocery/hygiene rate, shareable `?locality=spotsylvania-county`
  deep links, and a "What [locality] received" section: FY2025 education
  return + local option, with FY2021–FY2024 history in a dialog
  (Virginia Tax annual report Table 4.3), school counters with a
  "Schools & spending" dialog (VDOE FY2025), a local-government
  line with a "Local government" dialog (APA Comparative Report
  FY2025 amended: revenue by source, spending mix by function, and
  an illustrative, pooled-not-earmarked allocation of the
  local-option 1%), and a transportation line with a
  "Transportation projects" dialog (VDOT Six-Year Improvement
  Program FY2027–FY2032: projects assigned to the locality,
  programmed allocations, and the eight largest projects — a
  plan funded from pooled sources, not actuals and not paid by
  the locality's sales tax), and a "Follow $100" dialog tracing
  the tax on a $100 purchase through its components to their
  destinations (Sankey-style diagram plus a text table;
  statutory splits exact, pooled destinations illustrative).
- Plain-language definitions in expandable accordion sections — what
  the tax applies to, who sets and enforces each component, and where
  the money goes (including the split inside the state 4.3%) — plus
  scope notes, the 2027 voter-approved local-option caveat, and cited
  sources. Rate-breakdown components are pill buttons opening an
  explanation dialog. Longer version:
  [docs/definitions.md](docs/definitions.md).
- Light/Dark/Auto theme picker (single icon button — sun/moon/half-circle — with icon + label dropdown) — Auto by
  default, follows the OS live;
  the stored value is the mode, not the resolved theme.
- No analytics, no tracking, no external requests beyond the site's own
  data files. Vanilla HTML/CSS/JS; Python standard library tooling.

## Data

| File | What it is |
| --- | --- |
| [`data/rates.csv`](data/rates.csv) | Canonical dataset: locality, type, FIPS/locality code, slug, region, combined + component rates, grocery rate, effective/checked dates, source URL |
| [`data/rates.json`](data/rates.json) | Generated from the CSV for the website (do not hand-edit) |
| [`data/fiscal_history.csv`](data/fiscal_history.csv) | Canonical dollar history FY2021–FY2025: net collections by component (Virginia Tax annual reports, Tables 4.1/4.3) with derived General Fund/K-12 columns and per-row source URLs |
| [`data/fiscal_history.json`](data/fiscal_history.json) | Generated from the fiscal CSV for the website's dollar cards (do not hand-edit) |
| [`data/locality_distributions.csv`](data/locality_distributions.csv) | Per-locality education return + local option distributions, FY2021–FY2025 (133 localities/year) |
| [`data/locality_distributions.json`](data/locality_distributions.json) | Generated from the distributions CSV for the detail panel's received section (do not hand-edit) |
| [`data/school_divisions.csv`](data/school_divisions.csv) | FY2025 school-division context: counters, per-pupil funding sources, spending by function (VDOE Superintendent's Annual Report; NCES CCD school counts; VDOE meal eligibility) |
| [`data/locality_schools.csv`](data/locality_schools.csv) | Crosswalk from all 133 localities to the school division serving them, joint divisions explicit |
| [`data/school_context.json`](data/school_context.json) | Generated from the school CSVs for the detail panel's schools dialog (do not hand-edit) |
| [`data/local_government.csv`](data/local_government.csv) | FY2025 local-government context for all 133 localities: revenue by source and spending by function incl. capital projects and debt service (APA Comparative Report, FY2025 amended; 10 not-yet-reported localities blank, never estimated) |
| [`data/local_government.json`](data/local_government.json) | Generated from the local-government CSV for the detail panel's local-government dialog (do not hand-edit) |
| [`data/transportation_projects.csv`](data/transportation_projects.csv) | SYIP FY2027–FY2032 transportation aggregates for all 133 localities: project count, estimate by phase, cumulative + FY27–32 programmed allocations, expenditures (VDOT approved-projects dataset, retrieved 2026-12-10; district-wide/multi/statewide projects unassigned, canceled excluded) |
| [`data/transportation_top_projects.csv`](data/transportation_top_projects.csv) | Eight largest SYIP projects by current estimate per locality (929 rows; raw 2,802 project rows not committed) |
| [`data/transportation_projects.json`](data/transportation_projects.json) | Generated from the transportation CSVs for the detail panel's transportation dialog (do not hand-edit) |
| [`data/virginia-localities.geojson`](data/virginia-localities.geojson) | Simplified locality boundaries, joined to rates on FIPS/GEOID |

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

The test suite guards the dataset: exactly 133 localities, 95/38
county/city split, tier counts 94/28/8/3, components summing to the
combined rate, a 1:1 boundary join, and generated-data sync.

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
context layers (VDOE schools, APA local government, VDOT SYIP
transportation) against `data/source_metadata.json` and opens a
tracking issue with the refresh checklist; it never edits figures
itself — see [docs/updating-data.md](docs/updating-data.md).
Workflows (CI, split validate/build/deploy Pages, tag releases) are
documented in [docs/workflows.md](docs/workflows.md).

## License

Code is [MIT](LICENSE). Census boundary data is not copyrighted and is
used with acknowledgment to the U.S. Census Bureau; rates are factual
data published by Virginia Tax. See
[docs/data-sources.md](docs/data-sources.md) for details.
