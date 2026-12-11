# Updating the fiscal dollar figures

The dollar amounts on the site (state-split cards, component rows,
spending-details expandables) come from Virginia Tax's annual
reports. This is the runbook for the yearly refresh when a new report
lands. For rates, see [updating-rates.md](updating-rates.md).

## Sources and cadence

- Virginia Tax publishes an annual report for each fiscal year (ended
  June 30) as PDF **and Excel**, back to FY2006, linked from the
  [annual reports index](https://www.tax.virginia.gov/annual-reports).
  New reports have historically appeared in the autumn/winter after
  the fiscal year ends.
- Table 4.1 gives net collections by component; Table 4.3 gives the
  per-locality education return (share of state tax) and local-option
  distributions. Those two tables are all the datasets need.
- A scheduled workflow (`check-fiscal-updates.yml`, monthly
  November–February plus manual dispatch) watches the index. When a
  newer report appears it downloads the Excel edition, parses
  Tables 4.1/4.3, and opens or updates **one** tracking issue with
  the proposed `data/fiscal_history.csv` row, the year-over-year
  diff, and this checklist. It never edits data — a human verifies
  first, exactly as with rates. You can also run it by hand:

  ```
  python3 tools/check_fiscal_updates.py
  python3 tools/check_fiscal_updates.py --xlsx-file 2026.xlsx --fiscal-year 2026
  ```

  Exit codes: 0 = no new report, 2 = new report parsed (review
  needed), 3 = fetch failure, 4 = parse failure (report/index
  structure changed; the parser in `tools/check_fiscal_updates.py`
  needs attention — it fails loud rather than guessing).

## Adding a fiscal year

1. Open the new report PDF and spot-check Table 4.1 and the Table 4.3
   aggregate against the proposed row. Read the Table 4.1 footnotes
   for regime changes (new/expired components, rate or base changes,
   timing shifts) and record them in the row's `notes`. A component
   that did not exist that year is left blank with a note — never
   zero-filled inventively.
2. Append the verified row to `data/fiscal_history.csv` (derived
   columns: `general_fund_unrestricted` = General Fund column −
   education-return aggregate; `k12_total` = education return + SOQ)
   and the 133 per-locality rows to
   `data/locality_distributions.csv`.
3. Regenerate the JSON: `python3 tools/build_data.py`.
4. Update the static fallback figures in `index.html` (card amounts,
   history lines, totals sentence, source links). The JS renders
   from `data/fiscal_history.json` (the detail strip / History dialog
   renders from `data/locality_distributions.json`, also regenerated
   in step 3), but the fallback must match —
   `test_fiscal_fallback_matches_csv_and_json` asserts
   fallback == CSV == JSON.
5. Refresh the spending-details expandables for the new fiscal year:
   DOA ACFR + Comptroller preliminary report (General Fund pool;
   see updating-data.md), budget
   Item 125 (SOQ), VDOT Commonwealth Transportation Fund budget,
   NVTA and HRTAC annual reports to the Joint Commission on
   Transportation Accountability, CVTA audited financials. Keep the
   traceability labels honest: actuals vs appropriations vs
   cumulative plans.
6. Mirror in `docs/definitions.md` and `docs/data-sources.md`; update
   the README dataset table if coverage changed; add a CHANGELOG
   entry. Roll the hardcoded window labels forward too: the
   "History FY21–25" button in `index.html`, the compare-panel
   note, and the README/definitions FY ranges. The published
   window stays five years — append the new year and drop the
   oldest from the *display* labels, but keep all years in the
   CSVs (the five-year totals are computed from the latest five).
7. Full gate, then release (rc tag first):

   ```
   python3 tools/validate_data.py
   python3 tools/build_data.py --check
   python -m ruff check --no-cache .
   python -m pytest
   node --check assets/app.js
   ```

   `validate_data.py` checks fiscal years are contiguous, derived
   columns exact, components sum to the total, and locality
   distributions join 1:1 to `rates.csv` and sum to the aggregates.
8. Re-shoot screenshots if figures moved into view; close the
   tracking issue once the site matches the new report.

## Backfill notes (FY2021–FY2025)

The published series starts at FY2021 because the component structure
is stable from there (transportation consolidated in the
Commonwealth Transportation Fund; Central Virginia regional tax from
October 1, 2020). Earlier years exist in the same Excel format, but
component definitions shift underneath (no Central Virginia or
Historic Triangle tax, different transportation fund split), so
extending backwards needs per-year regime notes, not just more rows.
