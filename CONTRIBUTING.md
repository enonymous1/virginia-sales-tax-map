# Contributing

## Data rules (the important part)

- Canonical data is the CSVs in `data/` plus
  `data/virginia-localities.geojson`. The JSON files the website
  fetches are generated — never hand-edit them; run
  `python3 tools/build_data.py` and commit the result.
- Honesty rules: pooled money is labeled illustrative, never
  earmarked to a specific program; unavailable figures are shown
  unavailable, never estimated; collections/distributions are
  distinguished from appropriations, budgets, and plans.
- Every figure traces to a cited official source. Record new
  vintages in `data/source_metadata.json` and mirror provenance in
  `docs/data-sources.md` in the same commit.
- Refresh runbooks: [rates](docs/updating-rates.md),
  [fiscal figures](docs/updating-fiscal-data.md),
  [annual layers](docs/updating-data.md).

## Code

Vanilla HTML/CSS/JS and Python standard library only — no runtime
dependencies, no analytics, no external requests beyond the site's
own data files. External links open in a new tab. The theme
control is Light/Dark/Auto (Auto default, stored value is the
mode).

## Gate

Run the full gate before committing:

```
python3 tools/validate_data.py
python3 tools/build_data.py --check
python -m ruff check --no-cache .
python -m pytest
node --check assets/app.js
```

Add a `CHANGELOG.md` entry for user-visible changes. If the page
looks different, re-shoot the screenshots in `screenshots/` (real
captures of a local serve, desktop + mobile, dark + light) and
update `screenshots/manifest.json` hashes and dates in the same
commit.
