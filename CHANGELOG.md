# Changelog

All notable changes to this project are documented here. The format is
based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and
this project adheres to [Semantic Versioning](https://semver.org/).

## Unreleased

### Changed
- Region highlight chips replaced by a native Highlight select
  beside the locality combobox (inline-label row on mobile):
  controls shrink ~60px desktop / ~154px mobile and the map
  starts above the fold on phones. Same regions, dim/zoom, and
  live count announcement; selecting a locality outside the
  active highlight and clearing the selection keep the select
  in sync. Cache-bust 20261211q.

### Changed
- Header-integrated sticky nav replaces the floating pill:
  title, section nav, and theme in one 56px bar on desktop;
  on mobile the title row scrolls away and only the nav row
  stays pinned. Tagline and rates-checked line moved to a
  non-sticky intro under the bar. Follow-the-money, detail,
  compare, and definitions dialog buttons unified on one shared
  action-button class (the strip's Follow $100 sat 3px lower
  and wider than the same button in the detail card).
  Cache-bust 20261211p.

### Changed
- Minimal reorganization for the grown page: panels reordered to
  reader order (How each rate is built → Referenda → Meals +
  lodging → Definitions → Sources; core explanation before folded
  reference), sticky pill section nav (Map · How rates work ·
  Referenda · Meals + lodging · Definitions · Sources;
  single-row horizontal scroll on mobile, IntersectionObserver
  scrollspy with aria-current, scroll-margin on anchored
  sections, hidden in print, nav clicks open folded panels),
  State General Fund + Follow $100 entry strip in "How each rate
  is built" (GF was buried in a collapsed definitions accordion;
  Follow $100 was detail-only and now explains itself when no
  locality is selected), and detail dialog buttons grouped
  Money (History / Follow $100 / Compare) / Locality (Schools /
  Local government / Transportation / Taxable sales) with visible
  labels. No data or URL changes. Cache-bust 20261211o.

### Changed
- Referenda tracker and meals + lodging panels are now foldable
  accordions like Definitions/Sources: collapsed by default with
  headline counts in the summary (47 voted · 15 passed · 5 adopted;
  meals 82 reported · lodging 133 reported), hash links
  (#referenda / #meals-lodging) auto-open and scroll, print expands
  all, and Definitions' Expand/Collapse all now scopes to
  definitions+sources only. "How each rate is built" stays open.
  Cache-bust 20261211n.

### Added
- SYIP expended-to-date section (narrow; snapshot December 11,
  2026): inside the Transportation dialog only — cumulative
  expended across each locality's mapped, currently listed SYIP
  capital projects ($10,011,007,639 mapped across 2,641
  projects; $3,075,008,037 unmapped district-wide/multi/
  statewide excluded) and the eight largest projects by
  expended dollars (929 rows, $8,849,474,072) with same-row
  PE/RW/CN expended sums, PE/RW/CN + total estimate,
  cumulative/SYIP allocations, and expended as % of estimate
  (Spotsylvania cumulative $159,349,078; Mudd Tavern Road
  $23,782,290 at 92.5%; over-100% rows shown as published).
  Re-retrieved from the same SYIP service edition (last edited
  October 14, 2026) and verified by exact reproduction of the
  December 10 aggregates. Date-stamped living snapshot:
  construction-completed (330 mapped) and waiting-financial-
  closure (303) projects drop out of later SYIP cycles, so
  cumulatives can fall — not a lifetime or annual total. No
  annual or fund-source split (none in the source row);
  expended is mixed pooled funds, not sales tax; allocations
  are neither cash spent nor the current estimate; maintenance/
  operations stay outside the SYIP capital label. Anomalies
  pinned, not cleaned: 177 mapped projects expended over
  estimate (126 by >$1), 150 over allocations, 106 blank
  cumulative allocations ($431.9M expended, shown "not
  published", never $0). General Assembly coded actuals
  researched and deliberately not built (69.9% uncoded — no
  choropleth, ranking, ratio, or modal disclosure; documented
  in docs/data-sources.md). Canonical
  `data/transportation_expended_top_projects.csv`, generated
  lazy JSON, watcher `expended_*` metadata fields + runbook,
  guard tests, cache-bust 20261211m.
- Meals + lodging stacking layer (as of 2026-12-11): per-locality
  detail rows and a $50 meal / $150 night calculator (additive
  stacking; flat bed tax separate, never folded into a
  percentage), a panel with worked examples (Spotsylvania 11.3%
  $55.65 / 16.3% $174.45; Fairfax County 10% $55.00 / 15%
  $172.50; York 13% $56.50 / 12% + $2 $170.00), and dataset
  `data/meals_lodging.csv` + lazy JSON. Lodging from Virginia
  Tax's TOT Rate Chart (Excel updated 2026-07-28, sheet header
  2025-07-01; 133/133 reported, 9 explicit zeros, range 0–15%,
  flat bed taxes from footnotes, regional-inclusion flagged per
  row, Manassas Park split blank/unverified, Richmond TID and
  Sandbridge conditional notes). Meals from Weldon Cooper 2025
  (81/133 reported, stale, blank = not reported never zero) plus
  five locality-verified overrides (Spotsylvania, Fairfax County,
  York, Williamsburg, Fairfax City) for 82 reported / 51 not
  reported, range 0–10%; Virginia Tax Local Survey is
  property-only, VRLTA Jan 2026 cross-check only. County meals
  cap 6% (§58.1-3833), county TOT uncapped with 2–5% tourism
  earmark, James City/York +$2/night, regional TOT 3% Northern
  Virginia / 1% six Hampton Roads district cities (§§58.1-1743/
  1744, never inferred from the sales region), town overlay
  noted, platforms collect TOT since Oct 2022. Monthly watcher
  hashes the TOT chart and probes the Cooper table.

- November 2026 additional-tax referendum tracker (layer 1 of 3):
  pattern+color map layer (passed-adopted / pending / unknown /
  failed / scheduled / none) beside the unchanged current-rate
  choropleth, tracker table, timeline, and per-locality detail.
  47 localities voted Nov 3, 2026 (32 counties, 15 cities);
  15 passed, 32 failed in certified results (ELECT official
  export, Dec 7; Martinsville by 10 votes, 50.12% yes). 46
  school-capital-only, Fairfax City school/transportation/both
  (Planning District 8); Washington County scheduled Apr 6,
  2027. Ordinances as of Dec 11, 2026: 5 adopted (Waynesboro
  Nov 23; Fairfax City eff. Jul 1, 2027, Winchester, Prince
  Edward Dec 8; Albemarle Dec 9), 5 pending (Charlottesville /
  Martinsville advanced; hearings Radford Dec 14, Chesterfield
  Dec 16, Rappahannock Jan 4), 5 unknown. Authorized ≠ adopted
  ≠ collecting: no rate effective/collecting, Virginia Tax has
  published no 2027 dates, and the 120-day/first-of-month vs
  calendar-quarter conflict leaves May 1 / Apr 8 claims
  unresolved (Jul 1 clean; Waynesboro Apr 1 plausible).
  Canonical `data/referenda_2026.csv`, generated lazy JSON,
  docs/definitions/data-sources/updating, watcher metadata +
  ELECT/Virginia Tax probes with manual weekly runbook, guard
  tests, cache-bust 20261211k.

- Regional authorities layer (layer 3 of 3): the Transportation
  dialog now carries an FY2025 authority section for the 31
  member localities, plus the Historic Triangle tourism card —
  HRTAC (14 localities, $200.783M Virginia Tax sales tax,
  $499,684,584 debt-financed project expenditures, about 30
  project lines incl. HRBT UPC 115008, RD554 + FY2026–31 plan),
  NVTA (9, 70/30, $360.041M, per-locality 30% distributions
  Fairfax County $54,775,929 … Manassas Park $659,588 summing to
  $131,478,010, RD856; NoVA Gateway ~406 manually maintained
  entries labeled as such), CVTA (8 map localities + Town of
  Ashland, 35/50/15, $169.851M, distributions $114.353M, GRTC
  $34.306M, regional expenditures $35.876M, ~$341.9M carried
  forward, APA audit 22902 via cvtava.org; per-locality splits
  are not in the audit and stay blank), Historic Triangle (3,
  50/50, $30.247M; Tourism Council revenue $17,144,983,
  destination marketing $11,124,956, RD963; no per-locality
  split published, none estimated). Sales-vs-other-revenue
  split bars, largest projects (authority portion vs
  total/status/UPC), and SYIP do-not-add labeling throughout
  (authority money is inside the pooled SYIP allocations).
  Canonical `data/regional_authorities.csv` +
  `data/regional_authority_members.csv` +
  `data/regional_authority_projects.csv`, generated lazy JSON,
  guard tests, watcher metadata + recorded-report probes with a
  manual next-FY runbook (RD numbers are not predictable).

- School capital + debt layer with additional-tax profiles: the
  Schools dialog now shows FY2025 capital and debt two ways, never
  summed — locality books (APA amended Comparative Report:
  education capital $2,221,206,264 + education debt service
  $1,430,842,743 across 123 reporting localities, 10 not reported
  shown missing never zero, headline capital+debt per pupil for a
  locality's own division) beside division books (VDOE:
  facilities $1,918,932,182.31 + division-paid debt service
  $748,947,702.47 across 130 of 131 divisions; 46 divisions report
  zero debt because the locality pays it directly). Capital is
  labeled lumpy — a one-year snapshot. The eight
  additional-1%-school-tax localities (Charlotte, Danville,
  Gloucester, Halifax, Henry, Northampton, Patrick, Pittsylvania)
  get profiles: referendum/effective/expiry (Charlotte's expiry
  is the ordinance as amended June 30, 2040, not the ballot's
  August 1, 2050; Pittsylvania's failed 2021 question and passed
  2022 question distinguished), projects (Halifax and Gloucester
  high schools, Danville's $88M George Washington High School
  overhaul, Northampton's middle/high complex, …), and cumulative
  collections through FY2025 totaling $119,686,128 (Virginia Tax
  records via the Virginia Mercury). Exact FY2025 collections by
  locality are not open data — shown only for Pittsylvania
  County ($3,739,965.71, county dashboard), never as residuals.
  Canonical `data/school_capital.csv` (cross-checked against the
  APA/VDOE CSVs by the validator), generated lazy-loaded JSON,
  compare-table rows, guard tests, and watcher metadata/runbooks.
- State General Fund actuals layer: a dialog from the 2.025%
  state card with audited FY2025 expenditures by function
  ($34,099,267,000, Department of Accounts ACFR; Education 43.7%,
  Individual and Family Services 31.1%) and preliminary
  cash-basis service areas ($34,025,179,000, Comptroller RD451;
  K-12 $10.82B, Medicaid $7.69B, higher education $3.90B,
  corrections $2.00B), share bars against each table's stated
  denominator, and an illustrative pro-rata spread of the
  $3,248,514,350.38 sales-tax slice (about 9.5% of audited
  spending) — pooled, never traced to a program. Caveats in the
  dialog: income tax ($21.89B) dominates the pool, transfers
  in/out, pass-through distributions to localities (about
  $16.62B), and the $977.8M rebate committed at June 30, 2025
  for FY2026 issue (excluded from denominators). Canonical
  `data/general_fund.csv`, generated lazy-loaded JSON, validator
  and guard tests (sums/shares/slice), and the monthly
  data-refresh watcher now existence-probes the next ACFR page.

### Changed

- The state card previously quoted adopted FY2025 General Fund
  operating spending of about $31.8B; that adopted-budget
  operating figure is not audited total expenditures (different
  basis and scope) and is replaced by the audited $34.10B actual,
  with the reconciliation stated in place.

## 1.1.0 - 2026-12-11

### Removed

- A–Z index of localities section: the full-width multicolumn
  search combobox covers browsing/filtering all 133 localities.
  Legacy `#index` links are a graceful no-op.

### Changed

- Primary locality combobox stretches full width with a
  multicolumn menu (3 columns on desktop, 2 on tablet, 1 on
  mobile; short result lists collapse to one column), grid
  arrow-key navigation, and the same listbox semantics; the
  compare picker stays single-column. README intro/grammar/
  cross-reference fixes.

### Added

- Automation additions: monthly external-link checker
  (`tools/check_links.py`, stdlib only; doe.virginia.gov /
  data.virginia.gov / bls.gov datacenter-IP 403s are allowlisted as verify-by-hand) opening one
  tracking issue on breakage, and the data-refresh watcher now
  also existence-probes the next BLS OEWS May wage table and
  Census cartographic boundary file, with NCES CCD and VDOE
  nutrition eligibility as explicit schools sub-checks; all
  vintages recorded in `data/source_metadata.json` and
  validator-checked against the code constants.

- CI guards: the visible "Rates checked" date must match
  `data/rates.csv` checked_at everywhere it appears and stay under
  120 days old (quarterly human re-verification even when the
  weekly checker sees no change), and the first-load payload must
  stay within 118 KB gzip (tightened after the data-format pass) with the full layer datasets kept out of
  the eager load path.

- Taxable-sales panel: reported taxable sales by locality
  (Virginia Tax annual workbooks CY2022–CY2025 via
  data.virginia.gov) — detail-strip counter (CY2025 total, rank of
  133, per resident), a Taxable sales dialog (trend sparkline +
  year table, dealers, eight largest dealer NAICS business
  classifications with shares), and compare-table rows. Honesty
  caveat in the dialog: dealer-reported sales do not reconcile
  with local-option distributions (distributions imply a base
  roughly 1.4x the reported total; remote/use-tax sales are
  under-captured), so they never multiply out to the local-option
  dollars. Per-resident uses APA FY2025 population (unavailable
  for the 10 not-reported localities). Canonical
  `data/taxable_sales.csv` + `data/taxable_sales_top_categories.csv`,
  generated lazy-loaded JSON, detail-summary counter, and the
  monthly data-refresh watcher now also checks the CKAN catalog
  for a newer annual workbook. Spotsylvania CY2025: $2.44B
  reported, rank 14/133, $16,280 per resident.

- History sparkline: the History FY21–25 dialog now opens with an
  accessible chart (total received as an Ember area line plus
  education-return and local-option lines, zero baseline, labeled
  endpoints, legend, min/max and FY21→FY25 % change in the caption
  and aria description; the table remains the text equivalent), and
  the detail strip's received column carries a small total-received
  sparkline with endpoint/trend caption from the compact summary's
  new yearly-totals field (still no full dataset on page load).

- Compare two localities: the detail strip's Compare button opens
  a panel with a second combobox (the search combobox, factored
  into a shared factory) and a side-by-side table -- combined rate
  and stacked components, tax on $100, groceries, FY2025 received
  dollars plus the five-year total, school counters and per-pupil
  figures, local-government spending (total and per resident),
  and programmed transportation projects/allocations -- with a
  Difference column (second minus first). Shareable as
  `?locality=a&compare=b`; bad, missing-primary, and
  same-locality params get a notice instead of failing silently.
  Both localities are outlined on the map (solid = first, dashed
  blue = comparison); swap and clear controls included. The table
  reads only rates plus the compact detail summary (extended with
  the multi-year received total and per-pupil school figures), so
  comparing never triggers the lazy full-dataset loads.

- Payroll estimate panel in the Schools & spending dialog:
  positions × average pay by role. Instructional roles (teaching
  positions including counselors/librarians, principals, assistant
  principals, teacher aides, district-wide instructional) at the
  division's own average salaries from the full VDOE Table 19
  extraction; transportation/operations trades at BLS OEWS Virginia
  statewide mean wages (May 2025), each row labeled division or
  statewide. Base pay before benefits, FTE not headcount, unpriced
  positions counted, and the remainder against total disbursements
  shown so the panel reconciles (Spotsylvania priced roles ≈38.4%
  of spending; teaching-position base pay ≈44% of instruction).

- Annual data-refresh watcher: a monthly workflow
  (`check-data-updates.yml`, the 10th at 14:17 UTC plus manual
  dispatch) compares the school (VDOE Superintendent's Annual
  Report), local-government (APA Comparative Report), and
  transportation (VDOT SYIP) sources against the vintages recorded
  in the new `data/source_metadata.json` and opens or updates one
  tracking issue when a newer year, an amended report, or a dataset
  edit appears, with the per-source refresh checklist from
  `docs/updating-data.md`. It never edits data. The validator now
  checks the recorded vintages against the datasets.

- Follow-$100 flow: a "Follow $100" dialog traces the tax on a
  generally-taxable $100 purchase in the selected locality as a
  hand-rolled Sankey-style SVG (no chart library) plus an
  accessible table listing every flow in text. Components split
  exactly by statute (state 4.3% into General Fund 2.025% /
  K-12 1.375% / transportation 0.9%, local 1%, regional and
  additional/Historic Triangle where they apply, with the
  regional-authority and Historic Triangle statutory splits);
  pooled destinations (General Fund, school division, local
  general fund, Commonwealth Transportation Fund) are spread in
  actual FY2025 spending proportions and labeled illustrative,
  because no specific dollar can be traced past a pooled fund.
  Works for all four rate tiers; localities/divisions that had
  not reported a spending mix show that destination as pooled
  with the mix unavailable.

- School layer: the detail strip shows compact school counters
  (schools, ADM, teachers) and a "Schools & spending" dialog with the
  serving division's FY2025 counters, sales tax per pupil and share
  of per-pupil spending (the 1% education return plus 1/8% SOQ),
  spending mix by function with an illustrative allocation of the
  locality's education return (labeled pooled/not earmarked), staff
  positions by function, and free/reduced-price meal eligibility.
  New canonical datasets `data/school_divisions.csv` (131 divisions,
  VDOE Superintendent's Annual Report FY2025 + NCES CCD 2024-25
  school counts + VDOE nutrition eligibility) and
  `data/locality_schools.csv` (133-locality crosswalk, joint
  divisions explicit), generated `data/school_context.json`, and
  validation of the crosswalk join and spending sums. Northumberland
  County's unsubmitted FY2025 disbursement/staffing tables are shown
  as unavailable, not estimated. The history button label shortened
  to "FY21–24 history" so both buttons share one row.

- Transportation-projects layer: the detail strip shows a compact
  SYIP FY27–32 line (projects assigned, dollars programmed) and a
  "Transportation projects" dialog with counters (projects,
  programmed FY2027–FY2032 allocations, total current estimate
  by phase, cumulative allocations, expenditures to date) and
  the eight largest projects by estimate (description, route,
  UPC, estimate, cumulative + FY27–32 allocations, status).
  Source: VDOT Six-Year Improvement Program FY2027–FY2032
  approved projects, retrieved December 10, 2026 from the
  data.virginia.gov SYIP approved-projects dataset (point
  summary + line layers deduplicated by UPC: 2,802 unique
  projects). New canonical datasets
  `data/transportation_projects.csv` (133-locality aggregates)
  and `data/transportation_top_projects.csv` (top eight per
  locality, 929 rows — the raw project rows are not committed),
  generated `data/transportation_projects.json`, and validation
  of the 133-locality join, universe accounting, phase-estimate
  sums, and the top-eight cap/order. Assignment is by VDOT's
  published jurisdiction: bare independent-city names map to
  the city, 225 town projects map to their containing locality,
  and 125 district-wide/multi-jurisdictional/statewide projects
  (including Transform66 and the HRBT expansion) are listed as
  unmapped rather than dropped; 36 canceled projects are
  excluded. The dialog and docs label the SYIP a plan
  (programmed allocations, not actuals) funded from pooled
  Commonwealth Transportation Fund, federal, regional, and
  local sources — no project is paid by a locality's sales tax.

- Local-government layer: the detail strip shows a compact FY2025
  local-government line (total spending and spending per resident)
  and a "Local government" dialog with the locality's
  general-government revenue by source, spending mix by function
  (general administration, judicial, public safety, public works,
  health & human services, education, parks/recreation/culture,
  community development, non-departmental, capital projects, debt
  service) with a stacked bar, and an illustrative allocation of
  the locality's local-option 1% receipts in its actual spending
  proportions (labeled pooled in the general fund, not earmarked).
  Source: Virginia Auditor of Public Accounts Comparative Report of
  Local Government Revenues and Expenditures, FY2025 amended report
  (October 5, 2026; Exhibits A, B, B-2, C, D, E). New canonical
  dataset `data/local_government.csv` (all 133 localities; the 10
  that had not submitted FY2025 data as of the amended report carry
  blank figures and show as unavailable, never estimated),
  generated `data/local_government.json`, and validation of the
  133-locality join, the not-reported set, and revenue/spending
  sums. The education function overlaps the school layer (same
  division operating dollars reported through the locality); the
  dialog and docs say not to add the layers, and neither figure is
  the state 1% education return.

### Changed

- Data-format pass (measured, gzip): the map now draws precomputed
  SVG paths (`data/map_paths.json`, relative deltas at the same
  1-decimal precision the runtime Albers projection produced;
  80.2 KB -> 35.0 KB) instead of fetching/projecting the boundary
  GeoJSON, and the tabular generated website JSON is columnar
  (`{columns, rows}` + string dictionaries, floats exact at cents (strictly checked), minified; schools division flattened into columns) with
  the JS materializing only the selected locality's row. Canonical
  CSVs and GeoJSON remain the human-readable open-data downloads;
  generated files are sync-guard-tested against them. First load
  ~159 KB -> ~112 KB gzip (payload budget tightened 170 -> 118 KB);
  lazy layers ~157 KB -> ~123 KB if every dialog is opened.
  Binary/database formats (MsgPack/CBOR/SQLite/Parquet) were
  measured and rejected at 133 rows: decoder cost exceeds savings; detail-strip counters
  come from compact `data/detail_summary.json`, the five layer
  datasets lazy-load on dialog open (prefetch on hover/focus),
  dialog bodies render on open and cache per locality, and
  combobox rows build once with diff-only writes. First load
  overall ~271 KB -> ~112 KB gzip.

- README refresh: fresh real screenshots (desktop dark + light with
  Spotsylvania County selected and its detail strip visible, mobile
  dark/light side-by-side composite; manifest updated; compare-dark screenshot and taxable-sales counter included), a Mermaid
  rate-tier chart and a sources → tools → datasets → site/checkers
  flow diagram, and feature/data descriptions brought current
  (custom combobox, horizontal detail strip, payroll estimate,
  accessibility pass, source-metadata dataset).

- A–Z index of localities is now collapsible like the definitions
  and sources sections (native details/summary, collapsed by
  default, summary shows the 133-locality count; filter and list
  inside). It joins Expand all / Collapse all, hash auto-open
  (`#index`, including the skip link), and print expansion.

- Map card is full width (map capped at 1050px) and the locality
  detail card moved below it as a horizontal dashboard strip —
  rate breakdown, received dollars, and schools/local-government/
  transportation counters in columns with the modal buttons in one
  row — so selecting a locality grows sideways instead of growing a
  sidebar card and shifting everything below it. The placeholder
  keeps the same footprint (ghost preview columns) and the strip
  height is near-constant across localities. Scrollbars are now
  thin and themed (Ember thumb, transparent track, stable gutter)
  on the page, combobox, modals, and tables. Data modals widened
  to `min(92vw, 980–1080px)` so tables and the three state-split
  cards sit side by side; prose keeps a 72ch measure.

- Combobox chevron is now a real toggle button inside the input
  (rotates when open, `aria-expanded` synced) instead of a
  decorative span that did nothing when clicked, and a clear (×)
  button inside the input resets the selection (detail panel, map
  highlight, `?locality=`, index, region chip) whenever a locality
  is selected or text is present; closed-list Escape reverts typed text.
  Asset URLs are cache-busted so stale CSS can't strand the new
  markup unstyled.

- Locality search is now a custom combobox (AdminLTE/Bootstrap
  dropdown + list-group pattern, adapted — no framework) instead of
  the native datalist popup, which Chrome renders full-height,
  unstyled, and offset from the input. The menu anchors under the
  input at its width, caps at about eight rows with its own scroll,
  and each row shows the locality name (match highlighted), region,
  and a rate chip with the tier dot; the selected locality is
  checkmarked. Filter-as-you-type, no-matches state, full keyboard
  support (arrows/Home/End/Enter/Escape), combobox/listbox ARIA with
  `aria-activedescendant`, outside-click close, light/dark themed.

### Fixed

- Multicolumn combobox menu never visually closed once opened:
  the grid display rule outranked `.combobox-listbox[hidden]`,
  so select/Escape/outside-click/chevron flipped
  aria-expanded and the chevron but the box stayed painted.
  Grid display is now scoped to `:not([hidden])`, with a guard
  test that no listbox display rule can outrank `[hidden]`.

- Combobox could stay frozen open after a click: choosing
  required press and release on the exact same row, so a click
  that drifted a few pixels (or shifted under layout/scroll
  between mousedown and mouseup) silently cancelled. Release
  now chooses the row under the cursor (native select
  behavior), dragging off the menu still cancels, a stale
  pending press is cleared on window mouseup, and the trailing
  click/focus bounce after a choice cannot reopen the list.

- Pre-push audit pass (interaction traps, anti-patterns, docs):
  modal focus trap now inerts the background with a proper
  selector (inputs included, disabled/closed-details excluded),
  drag-selecting modal text to the backdrop no longer closes it,
  focus follows Swap / Full definitions / A–Z selection instead
  of stranding off-screen, horizontal scrollers are tab stops
  only when they overflow, map pan is clamped with disabled zoom
  states at the limits, one-finger horizontal touch drag pans
  (vertical still scrolls the page), explicit-Dark theme parity
  guarded, a crashed checker still opens its tracking issue, an
  unknown future rate tier paints a fallback instead of breaking,
  combobox drag-cancel/PageDown/scroll containment, theme-menu
  roving tabindex + focus-out close, exact dollars focusable and
  tap-to-toggle, map paths expose aria-pressed and pan to
  keyboard focus, all template interpolations escaped, init and
  dialog render errors show a retry instead of stuck "Loading…",
  workflows get timeouts + persist-credentials: false and the
  Pages/Release gates run the generated-data sync check, pipeline
  fetch caps/timeouts and strict rounding/flatten-collision
  guards, and FY labels in dialogs/compare derive from data
  vintages (guard-tested) instead of hardcoded years.

- Modal scroll trap: inner horizontal scrollers (Follow-$100
  diagram, data tables) carried `overscroll-behavior: contain`,
  and `overflow-x: auto` makes computed `overflow-y` auto too, so
  vertical wheel/touch over them was swallowed instead of chaining
  to the modal -- the dialog felt stuck/unresponsive. They now use
  the split value `contain auto` (contain horizontally, chain
  vertically); modal/combobox keep full `contain`, and the page
  behind is scroll-locked while a modal is open (restored on
  button/backdrop/Escape close, no layout shift).

- Accessibility/usability review pass: selecting via search or
  keyboard now moves focus to the detail heading instead of
  scrolling away from the search box; the map is one tab stop
  (roving tabindex, arrows/Home/End/PageUp/PageDown move between
  localities, Enter selects) with skip links past the map; the
  theme menu focuses the checked item on keyboard open and arrows
  work from the button. Detail-strip jargon glossed (students, not
  ADM; transportation plan, not SYIP; Census FIPS code), rates-
  checked/not-tax-advice line moved up by the tagline, select hint
  under the highlight chips (group renamed, selections announced
  with counts), sticky modal headers, consistent abbreviated
  dollar formats (history button now "History FY21–25" and the
  table includes FY2025), 40px+ touch targets for index rows and
  combobox buttons, bad `?locality=` links show a notice, index
  filter announces its count, external links announce "(opens in
  new tab)" to screen readers, duplicate headings deduped,
  VDOT UPC/PE/RW/CN glossed, and mobile detail action buttons sit
  above the context counters.

- Page scrolling no longer locks up over the map. The map's wheel
  handler used to `preventDefault` every wheel event (zooming
  instead), and `touch-action: none` trapped one-finger touch
  drags — with the map now full width that felt like the page
  freezing. Plain wheel and one-finger touch scroll the page;
  Ctrl/Cmd+wheel, trackpad/touch pinch, two-finger pan, drag
  (mouse/pen), and the +/− buttons zoom/pan the map.

## 1.0.0 - 2026-12-09

### Added

- Layout pass: the locality FY2021–FY2024 received history moved from
  an inline expanding section (which stretched the map card into a
  tall empty box) into a dialog opened from the detail card; map and
  detail cards now use natural heights with a sticky map card on
  desktop. "How each rate is built" breakdown components are pill
  buttons with stacked-bar color dots. Definitions and sources
  sections are AdminLTE-FAQ-style accordions (native
  `<details>`, rotating chevron, Expand all / Collapse all, hash
  auto-open, print-expanded); the rate table and A–Z index stay
  visible.

- Pre-push polish: SEO/social meta (canonical, Open Graph + Twitter
  summary-large-image card with a rendered 1200x630 map preview,
  light/dark `theme-color`), `404.html` redirect preserving
  `?locality=` deep links, `robots.txt` + single-URL `sitemap.xml`
  (all shipped by the Pages workflow). Accessibility pass (axe-core:
  zero violations): skip link to the A–Z index, legend group role,
  `aria-pressed` region chips, concise screen-reader announcement on
  selection instead of the whole detail panel, scoped table headers,
  44px-class control targets, stronger control borders (≥3:1),
  visible focus on summaries, `prefers-reduced-motion` respected for
  scrolling, and a dark-theme ramp whose luminance falls
  monotonically as the rate rises (deuteranopia-simulation checked;
  every rate is also given in text).

- Interactive choropleth map of Virginia general retail sales and use tax
  rates for all 133 localities (95 counties + 38 independent cities):
  94 at 5.3%, 28 at 6.0%, 8 at 6.3%, 7.0% in the Historic Triangle (3).
- Legend with tier counts, region highlight chips with zoom, hover
  tooltips, click/tap/keyboard selection, pan/zoom, name search, and a
  filterable A–Z index.
- Detail panel with stacked rate-component breakdown, tax on a $100
  purchase, grocery/hygiene rate, and shareable `?locality=` deep links.
- Plain-language definitions (on-page and `docs/definitions.md`): what
  the tax applies to, reduced/exempt/separate taxes, who sets each
  component and where its revenue goes (including the 2.025/1.375/0.9
  split inside the state 4.3%), who administers/enforces it, scope
  notes, 2027 local-option caveat, and cited sources (Virginia Tax
  rates checked December 9, 2026; Census Bureau 2025 cartographic
  boundaries).
- Selection sync: map click/tap, keyboard, search, A–Z index, and deep
  links all update the detail panel, highlight, search box, index
  active state, region chips, and `?locality=` URL identically.
- Light/Dark/Auto theme picker (single icon button sun/moon/half-circle, icon + label dropdown; Auto default,
  follows the OS live; aria-labels and checkmark on the active mode).
- Weekly automated update checker (`tools/check_for_updates.py` +
  `check-updates.yml`): watches Virginia Tax's rate table, opens one
  tracking issue on change/parse/fetch failure, never edits rates.
- Canonical dataset `data/rates.csv` with generated `data/rates.json`,
  boundary GeoJSON, stdlib-only build/validate/serve tools, pytest data
  integrity suite, CI, split validate/build/deploy Pages workflow, and
  tag-based releases with checksums.

- FY2025 actual dollar amounts in the definitions: $9.49B total net
  collections with per-component figures (state ≈$6.81B split
  ≈$3.25B General Fund / ≈$2.15B K-12 / ≈$1.41B transportation, local
  $1.88B, regional $360M/$201M/$170M, additional local $36.1M, Historic
  Triangle $30.2M), sourced from Virginia Tax's Annual Report Fiscal
  Year 2025 (Table 4.1/4.3) with the General Fund derivation noted.
  The "Inside the state 4.3%" cards also show the prior two fiscal
  years (FY2023/FY2024) from the corresponding annual reports, with
  the FY2023 half-year grocery-tax caveat.
- All external links open in a new tab (`target="_blank"
  rel="noopener noreferrer"`), including links cloned into the
  component modal; internal anchors stay same-tab.
- Expandable "Where it went — FY2025" spending details (native
  `details`/`summary`) under each state-split card and in each
  non-state component row, cloned into the component modal. Each
  labels its traceability (pooled General Fund/local funds cannot be
  traced to programs; K-12 distribution exact; transportation
  dedicated-but-pooled with statutory splits; regional authorities
  deepest) and distinguishes actual collections/distributions from
  appropriations/budgets and cumulative plans, with sources mirrored
  in `docs/definitions.md` and provenance in `docs/data-sources.md`.
- Fiscal-history backfill FY2021–FY2025: canonical
  `data/fiscal_history.csv` (Table 4.1 components + Table 4.3 education
  aggregate + derived unrestricted General Fund/K-12, regime-change
  notes per year) with generated `data/fiscal_history.json` driving
  the state-split cards (now a five-year history, static fallback
  guard-tested against the CSV), and
  `data/locality_distributions.csv` (per-locality education return +
  local option, 133 localities × 5 years, sums validated against the
  report aggregates).
- Fiscal update automation (`tools/check_fiscal_updates.py` +
  `check-fiscal-updates.yml`): monthly November–February watcher for a
  new Virginia Tax annual report; parses the Excel Tables 4.1/4.3
  with a stdlib-only xlsx reader and opens one tracking issue with
  the proposed `fiscal_history.csv` row, year-over-year diff, and
  verification checklist (including spending-details source refresh).
  Never edits data. Runbook: `docs/updating-fiscal-data.md`.
- Locality-received panel: selecting a locality now shows what it
  received in FY2025 — state 1% education return (by school-age
  population, not local sales) plus its own 1% local option — with
  FY2021–FY2024 history and a five-year total in an expandable,
  rendered from generated `data/locality_distributions.json`.

### Fixed

- Region labels (Northern Virginia, Central Virginia, Hampton Roads,
  Historic Triangle) now render in a dedicated layer above all locality
  fills, highlights, and dimming. Selecting a locality previously
  re-appended its path after the labels, so selected polygons covered
  the label text.
- Map and locality detail cards now stretch to equal height in the
  side-by-side desktop layout (stacked mobile layout keeps natural
  heights).
- "Link to this locality" replaced with a "Copy link to this
  locality" button anchored at the detail card's bottom: the URL
  already tracks the selection, so the button copies it to the
  clipboard with "Copied!" feedback (prompt fallback).
- Rate-component terms in "How each rate is built" are now clickable:
  each opens an accessible modal with that component's deeper
  explanation, cloned from the definitions section (single source),
  with source links and a "Full definitions" jump.
