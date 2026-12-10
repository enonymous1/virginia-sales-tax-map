# Updating the annual context layers

The school, local-government, and transportation layers are one-year
snapshots. Their recorded source vintages live in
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
`data/source_metadata.json` and [data-sources.md](data-sources.md)
in the same commit, add a CHANGELOG entry, and re-shoot screenshots
if figures on the page changed.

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
- **Refresh:** download the new year's Tables 1, 12, 13, 15, 17b,
  18, 19 (XLSX), the matching NCES Common Core of Data school
  directory, and the VDOE School Nutrition free/reduced-price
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
  into `data/transportation_projects.csv` and
  `data/transportation_top_projects.csv` (top eight per locality
  by current estimate). Update the universe-accounting constants
  and `UNMAPPED_JURISDICTIONS` in `tools/transportation_data.py`
  and the source strings in `render_transportation_json`.
- **Honesty checks:** the SYIP is a plan — programmed allocations,
  not actuals or money spent; project funding is pooled
  (Commonwealth Transportation Fund, federal, regional-authority,
  local match), so no project is "paid by" a locality's sales tax
  and locality totals are not a return on its sales tax;
  district-wide, multi-jurisdictional, and statewide projects stay
  unmapped and disclosed; canceled projects stay excluded and
  tallied; town-jurisdiction projects map to the containing
  county-equivalent.
