# Changelog

All notable changes to this project are documented here. The format is
based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and
this project adheres to [Semantic Versioning](https://semver.org/).

## 1.0.0 - 2026-12-09

### Added

- Interactive choropleth map of Virginia general retail sales and use tax
  rates for all 133 localities (95 counties + 38 independent cities):
  94 at 5.3%, 28 at 6.0%, 8 at 6.3%, 7.0% in the Historic Triangle (3).
- Legend with tier counts, region highlight chips with zoom, hover
  tooltips, click/tap/keyboard selection, pan/zoom, name search, and a
  filterable A–Z index.
- Detail panel with stacked rate-component breakdown, tax on a $100
  purchase, grocery/hygiene rate, and shareable `?locality=` deep links.
- Definitions, scope notes, 2027 local-option caveat, and cited sources
  (Virginia Tax rates checked December 9, 2026; Census Bureau 2025
  cartographic boundaries).
- Light/Dark/Auto theme picker (Auto default, follows the OS live).
- Weekly automated update checker (`tools/check_for_updates.py` +
  `check-updates.yml`): watches Virginia Tax's rate table, opens one
  tracking issue on change/parse/fetch failure, never edits rates.
- Canonical dataset `data/rates.csv` with generated `data/rates.json`,
  boundary GeoJSON, stdlib-only build/validate/serve tools, pytest data
  integrity suite, CI, split validate/build/deploy Pages workflow, and
  tag-based releases with checksums.
