# Updating the rates

Rates change when Virginia Tax publishes a new locality rate file — most
likely around January 1 and July 1, and during 2027 as voter-approved
additional local taxes take effect by ordinance. The update is a data
edit plus a test run; no code changes should be needed.

## Procedure

1. **Get the official file.** From Virginia Tax's
   [Retail Sales and Use Tax](https://www.tax.virginia.gov/retail-sales-and-use-tax)
   page, download the sales tax rates / locality codes Excel file and note
   the period it covers. Cross-check the tier table on the same page.
2. **Edit `data/rates.csv`** (the canonical dataset). For each changed
   locality update `combined_rate`, the component columns, `region` if it
   moved tiers, `effective_from`, and `checked_at`. Components must sum
   to the combined rate:
   - 5.3 = 4.3 state + 1.0 local
   - 6.0 = 4.3 + 0.7 regional transportation + 1.0 local
   - 6.3 = 4.3 + 1.0 local + 1.0 additional local (schools)
   - 7.0 = 4.3 + 0.7 regional + 1.0 Historic Triangle + 1.0 local
   - A newly approved additional tax on a 6.0% regional locality would be
     7.0 with a different composition (4.3 + 0.7 + 1.0 + 1.0) — record the
     components as they actually are, and update the definitions on the
     page if a new combination appears.
3. **Regenerate the JSON:** `python3 tools/build_data.py`
4. **Update the expected counts** if tiers moved: `EXPECTED_TIERS` in
   `tools/validate_data.py`, the tier/region count tests in
   `tests/test_data.py`, the counts in the "How each rate is built" table
   in `index.html`, and the checked date in `index.html` (Sources section
   and footer) and `docs/data-sources.md`.
5. **Run the full gate** (unpiped, so exit codes are real):

   ```
   python3 tools/validate_data.py
   python3 tools/build_data.py --check
   python -m ruff check --no-cache .
   python -m pytest
   node --check assets/app.js
   ```

6. **Eyeball the map** (`python3 tools/serve.py`): changed localities
   recolored, legend counts updated, detail-strip breakdown sums.
7. **Changelog + version:** add a `CHANGELOG.md` entry, bump the version
   in `pyproject.toml`, and cut a release tag (rc first) per
   [workflows.md](workflows.md).

## Boundaries

See [updating-data.md](updating-data.md#boundaries--census-cartographic-boundary-file)
for the Census boundary refresh (including regenerating
`data/map_paths.json` and the attribution year). If a locality is
added or removed, `data/rates.csv` must change in the same commit.
A new combined-rate tier also needs a `RATE_CLASSES` entry (and
legend swatch) in `assets/app.js` plus the validator's
`EXPECTED_TIERS` — a guard test ties the two together, and an
unknown tier paints a fallback color rather than breaking.

## Automated checking

`.github/workflows/check-updates.yml` runs `tools/check_for_updates.py`
**weekly (Mondays 14:17 UTC**, morning in Virginia) and on manual
`workflow_dispatch`. The schedule only runs after the repo is pushed and
Actions is enabled; after pushing, run it once by hand from the Actions
tab to prove it — expect a green run reporting "no change".

The checker fetches Virginia Tax's Retail Sales and Use Tax page (clear
User-Agent, 20-second timeout, at most one retry), parses the general
rate table, and compares the tiers, named locality lists, region
membership, and grocery rate against `data/rates.csv`. It also computes
a normalized-content hash of the parsed structure, so layout-only page
changes (hash unchanged) are distinguishable from rate changes (hash
moves). Exit codes: `0` no change, `2` change detected, `3` fetch
failure, `4` parse failure (page structure changed).

On anything other than "no change", the workflow opens or updates **one**
tracking issue ("Virginia Tax rate update check: action needed") with
the findings and the manual verification checklist. It never edits
`rates.csv` and never opens a PR that changes rates — a human confirms
the ordinance and effective date first.

### What it can and can't detect

- **Can:** Virginia Tax publishing a changed tier table — a locality
  joining/leaving the 6.3% list, a new tier (e.g. a regional locality
  adding the additional tax), region membership changes, a grocery-rate
  change, and page-structure breakage.
- **Can't:** referendum passage by itself, ordinance adoption that
  Virginia Tax hasn't published yet, or the effective date of a future
  rate. That is by design: **a passed referendum alone does not change
  the map until Virginia Tax lists the new rate/effective date.** The
  120-day ordinance rule (effective the first day of a month at least
  120 days after adoption) is also why weekly checking is ample — there
  is always months of lead time between adoption and the rate changing
  at registers.
