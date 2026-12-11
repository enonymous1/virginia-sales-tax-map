# Updating the annual context layers

The school, local-government, transportation, regional-authority,
taxable-sales, and state General Fund layers are one-year snapshots,
joined by the Nov 2026 referenda tracker (a weekly-moving status
layer, not a snapshot), the
BLS OEWS wage table
and the Census boundary file. Their recorded source vintages live in
[`data/source_metadata.json`](../data/source_metadata.json); a
monthly workflow (`check-data-updates.yml`, the 10th at 14:17 UTC
plus manual dispatch) runs `tools/check_data_updates.py` against
each live source and opens or updates **one** tracking issue when a
newer year, an amended report, or a dataset edit appears. It never
edits data — a human re-extracts and verifies first, exactly as
with [rates](updating-rates.md) and
[fiscal figures](updating-fiscal-data.md). Run it by hand any time:

```
python3 tools/check_data_updates.py
```

Exit codes: 0 = no change, 2 = change found (refresh needed),
3 = fetch failure, 4 = parse failure (a source's page/metadata
structure changed; the parser fails loud rather than guessing).
When several apply, change wins, then parse, then fetch; the
findings list every source either way.

After any layer refresh: regenerate the JSON
(`python3 tools/build_data.py`), run the full gate
(`tools/validate_data.py`, `tools/build_data.py --check`, ruff,
pytest, `node --check assets/app.js`), update
`data/source_metadata.json`, [data-sources.md](data-sources.md),
[definitions.md](definitions.md), the README dataset table, and
the `index.html` sources section in the same commit, add a
CHANGELOG entry, and re-shoot screenshots (updating
`screenshots/manifest.json`) if figures on the page changed.

## Schools — VDOE Superintendent's Annual Report

- **Watch:** the
  [Superintendent's Annual Report page](https://www.doe.virginia.gov/data-policy-funding/data-reports/statistics-reports/superintendent-s-annual-report)
  lists one section per school year. A section newer than the
  recorded `school_year` is the signal; the checker also reports
  whether the finance tables (12, 13, 15) are posted yet, since a
  new section can appear before the full table set. Note:
  doe.virginia.gov bot-blocks some datacenter IPs with HTTP 403, so
  the scheduled run may land as a fetch failure — open the page in
  a browser and compare the newest section by hand.
- **Sub-checks:** NCES Common Core of Data school directory
  (recorded `nces_ccd_year`) and VDOE School Nutrition
  free/reduced-price eligibility (recorded
  `nutrition_eligibility_date`) refresh with the school year; if
  either lags the VDOE tables, keep its recorded vintage and say
  so in the refresh commit rather than mixing silently.
- **Refresh:** download the new year's Tables 1, 12, 13, 15, 17b,
  18, 19 (XLSX), the matching NCES directory, and the nutrition
  eligibility report. Re-extract into `data/school_divisions.csv`
  (one row per operating division), re-check the 133-locality
  crosswalk in `data/locality_schools.csv` and
  `EXPECTED_RELATIONSHIPS` in `tools/school_data.py` for
  joint-division changes, and update the source strings in
  `render_school_json`. Table 19 (positions/average salaries) is
  extracted per the column map in `tools/school_data.py`
  (`TABLE19_COLUMNS`: teaching S/T, principals G/H, assistant
  principals M/N, aides W/X, district-wide Y/Z, keyed on division
  code in column A); cross-check that the teacher average,
  principals + assistant principals, and aide counts match the
  values already extracted from Tables 17b/18, and remember
  teaching positions include counselors/librarians while
  `teachers_fte` is classroom teachers only. Do not commit the
  downloaded XLSX files.
- **Honesty checks:** divisions that did not submit tables stay
  unavailable, never estimated; division sales-tax receipts are the
  1% education return **plus** 1/8% for Standards of Quality, not
  the return alone; the education return is pooled in the division
  budget, so the illustrative allocation stays labeled as such.

## Local government — APA Comparative Report

- **Watch:** the
  [APA local-government landing page](https://www.apa.virginia.gov/local-government)
  links the latest Comparative Report
  (`comparative-reports/<id>`). A different id than the recorded
  `report_id` means a newer fiscal year **or** a further amended
  report — the APA planned an additional FY2025 amendment once the
  last late reporters submit, which is exactly the kind of move
  this catches. Open the report page to see which it is.
- **Refresh:** download the machine-readable Excel workbook linked
  from the report page and re-extract Exhibits A, B, B-2, C, D, E
  into `data/local_government.csv` (the 133 county-equivalents
  only, joined on the APA locality code; towns are out of scope).
  Update `EXPECTED_NOT_REPORTED` in `tools/local_gov_data.py` to
  the new not-reported set and the source strings in
  `render_local_gov_json`.
- **Honesty checks:** not-reported localities stay blank and show
  as unavailable, never estimated; Exhibit A vs Exhibit B
  inconsistencies are stored as published with a row note; the
  Exhibit C education function is the school division's operating
  spending and overlaps the school layer — never add the layers;
  Exhibit B-2 local sales and use taxes can include regional
  returns and are not the 1% local option.

## School capital + additional-tax profiles

- **Watch:** no separate probe — the APA and VDOE figures ride the
  local-government and schools watches above. The recorded
  totals live under `school_capital` in
  `data/source_metadata.json` and are validator-checked against
  `tools/school_capital_data.py` constants.
- **Refresh:** when either source layer refreshes, rebuild
  `data/school_capital.csv` from the new `local_government.csv`
  (education capital/debt) and `school_divisions.csv` +
  `locality_schools.csv` (facilities, division-paid debt, ADM),
  update the universe constants (reported counts, totals,
  zero-debt division count) in `tools/school_capital_data.py` and
  `school_capital` in `data/source_metadata.json` together, and
  regenerate JSON. The validator fails if the CSV drifts from
  either source CSV.
- **Additional-tax profiles:** cumulative collections are not
  open data. Refreshing them means a new Virginia Tax records
  request (or a locality's own published dashboard, as with
  Pittsylvania's FY2025 figure) — never estimate a year from
  cumulative residuals. New levying localities (2026 law lets
  every locality ask voters; see the 2027 caveat) get a profile
  only once the tax is actually levied, with referendum/expiry
  from the ballot question or ordinance, conflicts labeled by
  basis as Charlotte's and Pittsylvania's are.
- **Honesty checks:** APA and VDOE views are never summed;
  not-reported stays blank, never zero; zero division debt means
  locality-paid debt excluded from division books; per-pupil only
  for a locality's own division; capital is lumpy, one year a
  snapshot.

## Transportation — VDOT Six-Year Improvement Program

- **Watch:** the ArcGIS FeatureServer behind data.virginia.gov
  dataset `ste-vdot-syip-apprvd-sum`. The checker reads the summary
  layer's `editingInfo.lastEditDate` plus a statistics query
  (project count, `CURRENT_YEAR`). A new `CURRENT_YEAR` is a new
  SYIP cycle (approved each June for the six fiscal years starting
  July 1); a moved last-edit date or count is an in-cycle
  re-publication worth re-extracting.
- **Refresh:** re-download both layers (point summary + line),
  dedupe by UPC preferring the summary layer, and re-aggregate
  into `data/transportation_projects.csv`,
  `data/transportation_top_projects.csv` (top eight per locality
  by current estimate), and
  `data/transportation_expended_top_projects.csv` (top eight by
  `TOTAL_EXPEND`, same-row PE/RW/CN expended + estimate +
  allocations, blanks blank) **together** — plan and expended
  snapshot share one service edition. Update the
  universe-accounting and expended-snapshot constants
  (`UNMAPPED_JURISDICTIONS`, mapped/unmapped/top expended
  totals, anomaly counts, `EXPENDED_RETRIEVED_AT`) in
  `tools/transportation_data.py`, the transportation
  `expended_*` fields in `data/source_metadata.json`, and the
  source strings in `render_transportation_json` /
  `render_expended_json`; regenerate JSON. Verify the
  re-aggregation against the previous aggregates before
  replacing them (the December 11, 2026 expended retrieval
  reproduced the December 10 aggregates exactly).
- **Honesty checks:** the SYIP is a plan — programmed allocations,
  not actuals or money spent; project funding is pooled
  (Commonwealth Transportation Fund, federal, regional-authority,
  local match), so no project is "paid by" a locality's sales tax,
  expended dollars are mixed funds (not sales tax), and locality
  totals are not a return on its sales tax; allocations are
  neither cash spent nor the current estimate; expended is a
  date-stamped living snapshot (completed/waiting-closure
  projects drop out of later cycles, cumulatives can fall) with
  no annual or fund-source split shown; maintenance/operations
  stay outside the SYIP capital label; district-wide,
  multi-jurisdictional, and statewide projects stay unmapped and
  disclosed; canceled projects stay excluded and tallied;
  town-jurisdiction projects map to the containing
  county-equivalent. Do not revive the General Assembly
  coded-actuals alternative (69.9% uncoded) as a choropleth,
  ranking, or ratio.

## Regional authorities — HRTAC / NVTA / CVTA / Historic Triangle

- **Watch:** next-year RD report numbers are not predictable
  (FY2025: HRTAC RD554, NVTA RD856, Historic Triangle RD963;
  CVTA audit via APA report 22902), so the checker
  existence-probes the four recorded report URLs in
  `regional_authorities.probe_urls`; the real signal is the
  manual fall check — HRTAC/NVTA JCTA annual reports (LIS report
  library search), CVTA audited statements (APA + cvtava.org
  resources), Williamsburg Tourism Council annual report.
- **Refresh:** re-extract into `data/regional_authorities.csv`,
  `data/regional_authority_members.csv`, and
  `data/regional_authority_projects.csv`; update constants in
  `tools/regional_authorities_data.py` and `regional_authorities`
  in `data/source_metadata.json` (including `probe_urls`)
  together. Sales-tax headlines come from the matching Virginia
  Tax annual report via `data/fiscal_history.csv`; authority-
  reported sales tax is carried separately (basis differs).
- **Honesty checks:** SYIP do-not-add labeling stays (authority
  money is inside pooled SYIP allocations); per-locality
  distributions only where published (NVTA Table 4) — CVTA and
  Historic Triangle splits stay blank while unpublished, never
  residual-derived; HRTAC spending is debt-financed; CVTA
  audited figures are rounded and unspent regional funds carry
  forward; NoVA Gateway entries are manually maintained.

## Nov 2026 referenda tracker — ELECT + locality ordinances

- **Watch:** no feed tracks ordinance status. The checker
  existence-probes the recorded ELECT official-results and
  Virginia Tax rate URLs in `data/source_metadata.json`
  (`referenda_2026.probe_urls`); a move/removal flags. The real
  cadence is manual and weekly until every passed locality is
  collecting or closed.
- **Refresh:** check council/board agendas and minutes for the
  15 passed localities (adopted / advanced / hearing / unknown),
  then Virginia Tax's retail sales tax page and locality rate
  file for published 2027 effective dates. Washington County
  votes April 6, 2027 — pull its certified result from ELECT
  after certification. Update `data/referenda_2026.csv`,
  constants in `tools/referenda_data.py`, and `referenda_2026`
  in `data/source_metadata.json` (`as_of`, `ordinance_counts`,
  `collecting`, `probe_urls`) together; regenerate JSON.
- **Honesty checks:** authorized is not adopted is not
  collecting — `collecting` flips only on a Virginia Tax
  published effective date that has arrived, and the rate itself
  changes through [updating-rates.md](updating-rates.md), not
  here. Unknown means no action found. Claimed start dates stay
  labeled unresolved while the 120-day/first-of-month rule
  (58.1-605.1) and calendar-quarter rule (58.1-605) conflict
  (May 1 / Apr 8 claims vs Jul 1 / Apr 1 quarter starts).

## Meals + lodging stacking — TOT chart + Weldon Cooper

- **Watch:** the checker downloads Virginia Tax's Transient
  Occupancy Tax Rate Chart Excel and hashes it (SHA-256 recorded
  in `data/source_metadata.json` under `meals_lodging`), and
  existence-probes the Weldon Cooper excise table. A hash change
  or a moved Cooper table flags; neither auto-updates figures.
- **Refresh:** on a chart change, re-profile the workbook before
  editing (county/city/town rows, footnotes for flat bed taxes
  and the Hampton Roads 1%, conditional TID/Sandbridge rows,
  effective dates) and re-derive the local/regional split per row
  — whether a chart rate includes the regional TOT varies and
  must never be assumed. On a new Cooper vintage, refresh meals
  from the excise table only (its TOT column stays unused), keep
  blank = not reported (never zero), and re-verify the five
  locality overrides (Spotsylvania, Fairfax County, York,
  Williamsburg, Fairfax City) plus Manassas Park's blank split.
  Update `data/meals_lodging.csv`, constants in
  `tools/meals_lodging_data.py`, and `meals_lodging` in
  `data/source_metadata.json` together; regenerate JSON.
- **Honesty checks:** county meals never above the 6% cap
  (58.1-3833); regional TOT only for the 9 Northern Virginia and
  6 Hampton Roads district localities, never inferred from the
  sales-tax region; flat bed tax stays out of every percentage;
  effective rates recompute from `data/rates.csv`.

## Taxable sales — Virginia Tax by locality

- **Watch:** the Virginia Open Data Portal CKAN catalog
  (`package_search?q=name:taxable-sales-data-by-locality-year-*`).
  One dataset per calendar year; a newer year whose resources
  include the annual workbook ("year YYYY all counties", or
  "full year YYYY - all counties" from CY2025) is the refresh
  trigger. Quarterly-only years ahead of the annual workbook are
  normal and informational only — quarterly sums do not yield
  the annual total. The recorded year's dataset
  `metadata_modified` moving flags a possible re-publication.
- **Refresh:** download the new year's annual XLSX (a browser
  User-Agent may be needed for the download redirect; do not
  commit the workbook) and re-extract the County + City sheets
  into `data/taxable_sales.csv` and the top-8 NAICS categories
  into `data/taxable_sales_top_categories.csv`, rolling the
  four-year window. Each locality block ends "<Locality> Total:",
  "Miscellaneous and Unidentifiable Total:", then "Total:" — the
  final Total (including miscellaneous) is the locality figure,
  and category rows plus the miscellaneous row must sum to it.
  Beware the All Counties/Cities + Grand Total rows after the
  last locality in each sheet, and the spelled-out
  Bedford/Fairfax/Franklin/Richmond/Roanoke County-vs-City
  blocks (other blocks are bare names joined by sheet). Update
  `STATE_TOTALS`/`FIRST_YEAR`/`LATEST_YEAR` in
  `tools/taxable_sales_data.py` from the state sheet, and the
  source strings in `render_taxable_sales_json`.
- **Honesty checks:** reported taxable sales do not reconcile
  with local-option distributions (distributions imply a larger
  base; remote/use-tax sales are under-captured) — never present
  them as the base the 1% was charged on or multiply them out
  next to the distribution dollars; per-resident uses APA
  population and stays unavailable for not-reported localities;
  ranks are computed, not published.

## State General Fund — DOA ACFR + Comptroller preliminary report

- **Watch:** existence probe of the next fiscal year's ACFR index
  page (`doa.virginia.gov/reports/ACFReport/<year>-ACFReport.shtml`);
  200 is the signal, 404 means not yet published. Recorded vintage:
  `general_fund` in `data/source_metadata.json`, mirrored by the
  constants in `tools/general_fund_data.py` (validator-enforced).
  The Comptroller's preliminary cash-basis report for that year
  (RD451 for FY2025) appears months before the ACFR; the refresh
  re-extracts both together so audited and cash figures stay the
  same fiscal year.
- **Refresh:** re-extract the ACFR Major Governmental Funds
  General Fund function lines (debt service = principal +
  interest) and the preliminary report's service-area table plus
  context figures (income tax, transfers, rebate commitment,
  distributions to localities by object, original/final budget)
  into `data/general_fund.csv`; update the sales-tax slice from
  the matching Virginia Tax annual report via
  `data/fiscal_history.csv`.
- **Honesty checks:** audited modified-accrual function shares
  and preliminary cash service-area shares keep separate
  denominators; the fund is pooled, so the pro-rata slice stays
  labeled illustrative and never says the slice funded a
  program; a rebate committed at year-end for next-year issue
  stays out of the expenditure denominators; adopted-budget
  figures are never quoted as actuals.

## Payroll wages — BLS OEWS

- **Watch:** existence probe of the next May release's Virginia
  state table (`bls.gov/oes/<year>/may/oessrcst.htm`); 200 is the
  signal, 404 means not yet published. Note bls.gov 403s
  datacenter probes (verified 2026-12-11), so the scheduled run
  may land as a fetch failure — open the next May table in a
  browser by hand. Recorded vintage:
  `bls_oews` in `data/source_metadata.json`, mirrored by
  `BLS_OEWS_VINTAGE`/`BLS_OEWS_URL` in `tools/school_data.py`
  (validator-enforced).
- **Refresh:** update the two statewide-tier wages (53-3051 bus
  drivers, 37-2011 janitors/cleaners) and the vintage constants
  together, regenerate JSON. Statewide proxies, never division
  pay; labels unchanged.

## Boundaries — Census cartographic boundary file

- **Watch:** existence probe of next year's
  `cb_<year>_us_county_500k.zip`; recorded `boundaries.year`.
- **Refresh:** rebuild via `tools/build_boundaries.py` (it
  asserts 133 localities = 95 counties + 38 cities), diff
  Virginia shapes/GEOIDs first, keep the 133-locality 1:1 FIPS
  join (Bedford City absent), regenerate `data/map_paths.json`
  via `python3 tools/build_data.py`, and update the metadata +
  Census attribution year (README and `index.html` sources) in
  the same commit. Virginia shapes rarely
  change; a no-op diff still bumps the recorded year only if the
  file was actually re-extracted.
