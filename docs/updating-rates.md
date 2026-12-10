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
   recolored, legend counts updated, detail panel breakdown sums.
7. **Changelog + version:** add a `CHANGELOG.md` entry, bump the version
   in `pyproject.toml`, and cut a release tag (rc first) per
   [workflows.md](workflows.md).

## Boundaries

Locality boundaries change rarely (annexations, reversions). To refresh
them from a newer Census cartographic boundary file, update `SOURCE_URL`
in `tools/build_boundaries.py`, run it, and confirm the feature count is
still 133 and the boundary join test passes. If a locality is added or
removed, `data/rates.csv` must change in the same commit.
