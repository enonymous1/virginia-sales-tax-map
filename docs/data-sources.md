# Data sources & provenance

For what each rate component means, who sets/enforces it, and where
the revenue goes, see [definitions.md](definitions.md).

## Rates — Virginia Department of Taxation

- **Source:** Virginia Tax, [Retail Sales and Use Tax](https://www.tax.virginia.gov/retail-sales-and-use-tax)
  rate table, plus the downloadable locality rate/code Excel file linked
  from that page and from the
  [Sales Tax Rate and Locality Code Lookup](https://www.tax.virginia.gov/sales-tax-rate-and-locality-code-lookup).
- **Checked:** December 9, 2026. The workbook period in effect was
  January 1, 2026 – present, which is the `effective_from` recorded in
  `data/rates.csv`.
- **Tiers:** 5.3% in 94 localities (everywhere else), 6.0% in the 28
  Northern Virginia / Hampton Roads / Central Virginia transportation
  region localities, 6.3% in 8 additional-local-tax localities, 7.0% in
  the 3 Historic Triangle localities. Components and region membership
  are recorded per locality in `data/rates.csv`.
- **Traps handled:** same-name county/city pairs (Fairfax, Franklin,
  Richmond, Roanoke) are distinct localities with distinct FIPS codes;
  Charles City is a county; Mecklenburg County is authorized for the
  additional tax but is **not** in Virginia Tax's current 6.3% list, so
  it stays at 5.3%; Bedford City reverted to a town in 2013 and is not a
  locality.
- **2027 caveat:** rates.csv records rates in effect as checked.
  Referendum outcomes live in the separate tracker dataset below;
  no passed referendum changes a rate here until Virginia Tax
  publishes an effective date and the rate runbook applies it.
  See [updating-rates.md](updating-rates.md).

## Nov 2026 referenda tracker — ELECT + locality ordinances

November 2026 additional-tax referenda tracker (as of December 11,
2026): 47 localities voted November 3 (32 counties, 15 cities),
15 passed and 32 failed in certified results (ELECT, December 7);
46 questions were school capital only, Fairfax City (Planning
District 8) school capital / public transportation / both;
Washington County votes April 6, 2027. Ordinances: 5 adopted
(Waynesboro Nov 23; Fairfax City, Winchester, Prince Edward
Dec 8; Albemarle Dec 9), 5 pending (Charlottesville/Martinsville
advanced; hearings Radford Dec 14, Chesterfield Dec 16,
Rappahannock Jan 4), 5 unknown. Authorized is not adopted is not
collecting: no new rate is effective or collecting and Virginia
Tax has published no 2027 dates. The 120-day/first-of-month rule
(58.1-605.1) conflicts with the calendar-quarter rule (58.1-605):
May 1, 2027 claims meet the first, not the second; Winchester's
Apr 8 claim meets neither as written; Jul 1, 2027 (Fairfax City)
meets both; Waynesboro could plausibly start Apr 1. Current-rate
choropleth unchanged; referenda map layer is pattern+color.

- **Votes:** Virginia Department of Elections official November 3,
  2026 results export (created December 7, 2026;
  `enr.elections.virginia.gov/cdn/results/virginia/export-2026-November-General.json`),
  cross-checked against the ELECT results pages. Yes % = yes /
  (yes+no). Martinsville passed by 10 votes (2,089–2,079, 50.12%).
- **Ordinance status:** locality agendas, minutes, and ordinances
  where available (Waynesboro, Fairfax City, Prince Edward,
  Albemarle, Rappahannock), otherwise local reporting of council /
  board action (Winchester, Charlottesville, Martinsville,
  Radford, Chesterfield, Richmond plan). Each CSV row carries its
  source URL and `checked_at` 2026-12-11. "Unknown" means no
  action found by that date, not proof none happened.
- **Virginia Tax:** retail sales tax page checked December 11,
  2026 — still the four current tiers, no 2027 dates for these
  localities. Claimed start dates are the localities', labeled
  unresolved where the 120-day and calendar-quarter rules differ.
- **Dataset:** [`data/referenda_2026.csv`](../data/referenda_2026.csv)
  canonical (48 rows: 47 voted + Washington County scheduled);
  `data/referenda_2026.json` generated, loaded lazily by the map
  layer / tracker section.

## Meals + lodging stacking — Virginia Tax TOT chart + Weldon Cooper 2025

Meals + lodging stacking (as of December 11, 2026): a restaurant
meal pays the general sales tax plus a local meals (food and
beverage) tax, and a hotel night pays sales tax plus a transient
occupancy tax (TOT), added on the same charge (additive, never
compounded). Flat bed taxes per night are modeled separately and
never folded into a percentage. **Blank means not reported, never
zero.**

- **Lodging (all 133 reported):** Virginia Tax, *Transient
  Occupancy Tax Rate Chart* (Excel from the facts & figures page,
  site-labeled updated July 28, 2026; the sheet header still reads
  July 1, 2025). Localities must report county/city/town TOT rates
  to the Department under Va. Code 58.1-210.1 (Tax Bulletin 23-5);
  changes take effect no earlier than the first day of the calendar
  quarter after enactment, so unreported changes lag. Profile: 334
  sheet rows = 133 map localities + ~194 towns + conditional rows
  (Richmond Region Tourism Improvement District +2% for hotels
  with 40+ rooms in Chesterfield, Hanover, Henrico, Colonial
  Heights, Richmond; Virginia Beach Sandbridge 10.5%). Chart range
  0–15% (Bristol City 15%); 9 explicit zeros. Footnotes carry flat
  bed taxes ($1.25 Alexandria; $1 Chesapeake/Lynchburg/Newport
  News/Suffolk; $2 James City/York/Hampton/Poquoson/Virginia
  Beach/Williamsburg; $3 Danville/Norfolk/Portsmouth) and mark the
  1% Hampton Roads regional TOT on six district cities. Whether a
  chart rate already includes the regional TOT varies by row
  (Northern Virginia rows mostly include the 3%; Fairfax City and
  Manassas chart rates are local-only; Arlington's chart rate
  omits its 0.25% tourism piece; Manassas Park's split is
  unverified and stays blank). One spot error: the Henrico TID row
  carries Henry County's FIPS. Chart SHA-256 is recorded in
  `data/source_metadata.json` and watched monthly.
- **Meals (82 reported, 51 not reported):** Weldon Cooper Center,
  *Virginia Local Tax Rates 2025*, meals/TOT/cigarette/admissions
  excise table. The book covers 79 counties, 29 cities, and 1 town
  (Rocky Mount); it reports a meals rate for 81 of the 133 map
  localities (10 explicit zeros, range 0–10%). The 2025 vintage is
  stale for 2026 changes and its TOT column is inconsistent
  (Spotsylvania blank; Stafford shown 11% where the chart has
  Stafford 5% and Spotsylvania 11% from Jul 2026; Fairfax County
  meals 0 pre-2026), so Cooper is used for meals only, labeled by
  vintage, and five locality-verified overrides are layered on
  top: Spotsylvania meals 6% (since Oct 2023) / TOT 11% (since
  Jul 2026), Fairfax County meals 4% (since Jan 2026, excluding
  Clifton/Herndon/Vienna) / TOT 9% including regional, York meals
  6% (since Jul 2026) / TOT 5% + $2, Williamsburg meals 6.5% /
  TOT 7% + $2 (Ordinance 25-02), Fairfax City meals 4.5%.
  Virginia Tax's Local Tax Rates Survey covers property taxes
  only and cannot fill the meals gap. VRLTA's January 2026 meals
  & lodging study (data as of Nov 2025) was a cross-check only:
  ranges agree (meals to 10%, TOT to 15%) but its "effective TOT"
  is local-only for several Northern Virginia localities.
- **Rules:** county meals tax capped at 6% (58.1-3833); city/town
  meals uncapped by that section. County TOT has no rate cap;
  the 2–5% band is earmarked for tourism promotion (pre-2020 uses
  grandfathered), above 5% unrestricted. James City/York add a
  flat $2/night (58.1-3823(C)). Regional TOT: 3% Northern Virginia
  (9 localities, 58.1-1743/1744) and 1% in the six Hampton Roads
  transportation-district cities — not the 11-locality sales
  region or 14-member HRTAC; do not infer it from the sales-tax
  region field. Towns inside counties may levy their own
  meals/TOT (county/city level only here). Booking platforms have
  collected/remitted TOT since October 1, 2022 (58.1-3826).
- **Dataset:** [`data/meals_lodging.csv`](../data/meals_lodging.csv)
  canonical (133 rows: meals rate/reported/source, TOT chart/local/
  regional rates, chart-includes-regional flag, flat bed tax,
  effective meal/lodging rates, conditional notes);
  `data/meals_lodging.json` generated, loaded lazily on selection.

## Revenue amounts — Virginia Tax Annual Reports FY2021–FY2025

- **Source:** Virginia Department of Taxation annual reports for
  [FY2021](https://www.tax.virginia.gov/sites/default/files/inline-files/2021-annual-report.pdf),
  [FY2022](https://www.tax.virginia.gov/sites/default/files/inline-files/2022-annual-report.pdf),
  [FY2023](https://www.tax.virginia.gov/sites/default/files/inline-files/2023-annual-report.pdf),
  [FY2024](https://www.tax.virginia.gov/sites/default/files/inline-files/2024-annual-report.pdf),
  and
  [FY2025](https://www.tax.virginia.gov/sites/default/files/inline-files/2025-annual-report.pdf)
  (fiscal years ended June 30), Table 4.1 and Table 4.3 in each, in
  the Excel editions linked from the
  [annual reports index](https://www.tax.virginia.gov/annual-reports)
  (PDF + Excel are published for every year since FY2006; each CSV row
  records both source URLs).
- **Datasets:** [`data/fiscal_history.csv`](../data/fiscal_history.csv)
  is canonical — one row per fiscal year FY2021–FY2025 with every
  Table 4.1 component, the Table 4.3 education-return aggregate, and
  derived `general_fund_unrestricted` / `k12_total` columns.
  [`data/locality_distributions.csv`](../data/locality_distributions.csv)
  carries Table 4.3 per locality (education return + local option,
  133 localities × 5 years, joined to `rates.csv` slugs; sums match
  the report aggregates). `data/fiscal_history.json` and
  `data/locality_distributions.json` are generated from the CSVs by
  `tools/build_data.py`; they drive the site's dollar cards (with
  guard-tested static fallback text) and the detail panel's
  locality-received section.
- **Used for:** the actual dollar figures in the definitions (on-page
  and [definitions.md](definitions.md)) — FY2025 per-component amounts
  ($9.49B total net state + local collections) and the five-year
  history on the "Inside the state 4.3%" cards (totals $7.94B FY2021,
  $8.81B FY2022, $9.23B FY2023, $9.24B FY2024, $9.49B FY2025). The
  unrestricted General Fund figures (FY2021 ≈$2.69B … FY2025 ≈$3.25B)
  are derived: each report's General Fund column minus that year's 1%
  education return to localities in Table 4.3 (FY2025: $4.81B −
  $1.56B). K-12 figures are the education return plus the Standards
  of Quality line; transportation is the Commonwealth Transportation
  Fund line.
- **Regime changes in the window** (also in each CSV row's `notes`):
  Central Virginia's 0.7% regional tax began October 1, 2020, so
  FY2021 is a partial year for it, and FY2021 is the first year
  transportation revenues were consolidated in the Commonwealth
  Transportation Fund; the additional local tax began in Halifax
  (FY2021) and Henry (FY2021) Counties and expanded in FY2022–FY2024;
  state tax on groceries ran all of FY2021–FY2022 and half of FY2023
  (eliminated January 1, 2023), lifting those years' education/K-12
  figures; the accelerated June dealer payment was eliminated for
  June 2022 (a timing shift). Amounts are net collections and vary
  yearly. Updating: [updating-fiscal-data.md](updating-fiscal-data.md).

## Spending details — budgets, appropriations, authority reports

The expandable "Where it went — FY2025" details (on-page and in
[definitions.md](definitions.md)) mix three kinds of figures, each
labeled in place: **actual collections/distributions** (Virginia Tax
annual reports, above; CVTA audited financials), **appropriations/
budgets** (spending authority, not audited actuals), and **plans/
cumulative program totals** (labeled as such). Pooled components
(General Fund, local general funds, Commonwealth Transportation
Fund) are explicitly not traced to specific programs.

- **General Fund actuals:** Department of Accounts,
  [FY2025 Annual Comprehensive Financial Report](https://www.doa.virginia.gov/reports/ACFReport/2025-ACFReport.shtml)
  ([Major Governmental Funds statement](https://www.doa.virginia.gov/reports/ACFReport/2025/G_Major_Governmental_Funds.pdf),
  p. 50: audited modified-accrual General Fund expenditures by
  function, $34,099,267,000) and the Comptroller's
  [General Fund Preliminary (Unaudited) Annual Report FY2025 (RD451)](https://rga.lis.virginia.gov/Published/2025/RD451/PDF)
  (cash basis: 41 significant service areas totaling
  $34,025,179,000, p. 12, plus revenue/transfer/rebate/object
  context). Canonical dataset
  [`data/general_fund.csv`](../data/general_fund.csv) (8 function
  rows, 41 service-area rows, 13 context rows, per-row source and
  basis); `data/general_fund.json` is generated and lazy-loaded by
  the General Fund dialog. The $3,248,514,350.38 sales-tax slice
  is the derived `general_fund_unrestricted` from
  `fiscal_history.csv` (about 9.5% of audited expenditures).
  Function shares use the audited denominator, service-area
  shares the cash denominator — never mixed. The adopted FY2025
  operating figure of about $31.8B previously quoted from the
  House Appropriations biennial overview was an adopted-budget
  operating number, not audited total expenditures, and has been
  replaced by the audited actual (RD451 original-budget total
  $34.41B, final budget $39.66B). The $977,843,000 income-tax
  rebate was committed fund balance at June 30, 2025, issued in
  FY2026, and is excluded from every expenditure denominator.
  Watcher: next-year ACFR page existence probe (see
  [updating-data.md](updating-data.md)).
- **K-12 / Standards of Quality:** budget
  [Item 125](https://budget.lis.virginia.gov/item/2024/1/HB30/introduced/1/125/PDF/)
  appropriation detail as introduced (SOQ detail total about $8.42B;
  the $1.76B "Sales Tax" line is an appropriated estimate reconciled
  to collections, distinct from the $1,564,222,650 actual education
  return in Virginia Tax Table 4.3).
- **Transportation:** VDOT,
  [FY2025 Commonwealth Transportation Fund budget](https://www.vdot.virginia.gov/media/vdotvirginiagov/about/budget-and-financing/ctf-budget-2025_acc06192024.pdf)
  ($10.0B total budget; statutory 51/49 and Transportation Trust Fund
  splits; about $790M public transportation and $636.7M locality
  road-maintenance assistance as budget distributions);
  [Six-Year Improvement Program](https://syip.virginiadot.org/Pages/reports.aspx)
  for project-level plans.
- **Regional authorities:** NVTA
  [FY2025 annual report RD856](https://rga.lis.virginia.gov/Published/2025/RD856)
  (135 projects, nearly $3.7B committed and about $1.25B local
  distributions are cumulative); HRTAC
  [FY2025 report RD554](https://rga.lis.virginia.gov/Published/2025/RD554)
  ($5.3B HRTAC-controlled share of project costs under agreement,
  cumulative program figure); CVTA
  [FY2025 audited financial report](https://www.apa.virginia.gov/local-government/reports/Financial-Reports/22902)
  via the Auditor of Public Accounts (revenues $244.3M including
  fuels tax and interest; expenses $185.2M); Historic Triangle
  Williamsburg Tourism Council
  [FY2025 annual report RD963](https://rga.lis.virginia.gov/Published/2025/RD963)
  (revenue $17,144,983, destination marketing $11,124,956).
  Regional authorities also receive fuels/other taxes — the 0.7%
  sales tax is one stream. Full layer:
  `data/regional_authorities.csv` +
  `data/regional_authority_members.csv` +
  `data/regional_authority_projects.csv` (31 distinct map
  localities; NVTA per-locality distributions sourced, CVTA/
  Historic Triangle per-locality splits unpublished and blank;
  authority money is inside pooled SYIP allocations — do not
  add).

## Schools — VDOE Superintendent's Annual Report FY2025, NCES CCD

- **Sources:** Virginia Department of Education,
  [Superintendent's Annual Report](https://www.doe.virginia.gov/data-policy-funding/data-reports/statistics-reports/superintendent-s-annual-report)
  2024-2025 tables (XLSX): Table 1 membership, Table 12 receipts,
  Table 13 disbursements by function, Table 15 per-pupil sources,
  Table 17b instructional positions, Table 18 support positions by
  function, Table 19 positions/average salaries. School counts from
  the NCES Common Core of Data 2024-25 school directory
  (`ccd_sch_029_2425_w_1a_073025.zip`, open/new/reopened schools,
  joined on the Virginia division code in `ST_LEAID`).
  Free/reduced-price meal eligibility from VDOE School Nutrition,
  LEA-level report as of October 31, 2024.
- **Datasets:** [`data/school_divisions.csv`](../data/school_divisions.csv)
  is canonical — one row per operating division (131 rows: 129 serving
  the 133 county-equivalents, plus the Colonial Beach and West Point
  town divisions). [`data/locality_schools.csv`](../data/locality_schools.csv)
  is the explicit 133-locality crosswalk.
  `data/school_context.json` is generated from both.
- **Crosswalk exceptions:** Alleghany Highlands serves Alleghany
  County + Covington City; Fairfax County/City, Greensville
  County/Emporia City, and Williamsburg/James City County are jointly
  operated and VDOE reports under the fiscal-agent division, so both
  localities show the shared division's stats (labeled, never summed
  across localities). Westmoreland and King William show their county
  divisions; Colonial Beach and West Point towns run their own.
- **Sales-tax receipts vs education return:** division sales-tax
  receipts (Tables 12/15) are the 1% education return **plus** a
  further 1/8% for Standards of Quality, so they run about 12.5%
  above the Table 4.3 education return (Spotsylvania FY2025:
  $34,433,267 receipts vs $30,505,220 return; $1,442 per pupil,
  ~9.1% of $15,867 per-pupil operating spending).
- **Gaps, stated not filled:** Northumberland County did not submit
  FY2025 disbursement/staffing tables, so its spending mix and staff
  counters are unavailable (counters from Tables 1/15, NCES, and
  nutrition still show). Meals *served* by division is not published
  as a clean downloadable table, so the site shows meal *eligibility*
  plus food-service spending instead. Bus/driver/mileage detail is
  collected by VDOE through a login-only system, so transportation
  shows as spending (Table 13) and trades positions (Table 18).
- **Honesty rule:** the education return is pooled in the division
  budget. The site's illustrative allocation spreads a locality's
  return in the division's actual spending proportions and labels it
  illustrative — it is not a trace of specific dollars.
- **Payroll estimate panel:** positions × average pay, two labeled
  tiers. Instructional roles use the division's own average
  salaries from the full Table 19 extraction (teaching positions,
  principals, assistant principals, teacher aides, district-wide
  instructional positions; column map in `tools/school_data.py`
  `TABLE19_COLUMNS`). Table 19 teaching positions include classroom
  teachers, guidance counselors, librarians, and technology
  instructors, so counselors/librarians — who have no separate
  Table 19 salary — are priced inside the teaching-positions
  average; teacher averages include supplemental salaries/wages
  but not employee bonuses. Table 19 prices no support roles, so
  transportation/operations trades use BLS OEWS Virginia statewide
  mean annual wages, May 2025 estimates
  ([state table](https://www.bls.gov/oes/2025/may/oessrcst.htm),
  verified 2026-12-10): school bus drivers $53,390 (53-3051, proxy
  for all transportation trades), janitors/cleaners $36,490
  (37-2011, proxy for all operations trades). Statewide proxies are
  not division pay. Base pay before benefits; the remainder against
  total disbursements (benefits, unpriced roles such as
  clerical/food-service/health, non-personnel, capital, debt) is
  shown, never allocated. Role definitions live in
  `tools/school_data.py` (`PAYROLL_ROLES`) and ship in
  `school_context.json` so site and estimator cannot drift.

## Local government — APA Comparative Report FY2025 (amended)

- **Source:** Virginia Auditor of Public Accounts (APA),
  [Comparative Report of Local Government Revenues and
  Expenditures, FY2025 amended report](https://www.apa.virginia.gov/local-government/reports/comparative-reports/24854)
  (October 5, 2026; original report April 26, 2026 at
  [comparative-reports/23740](https://www.apa.virginia.gov/local-government/reports/comparative-reports/23740)),
  machine-readable Excel workbook linked from the report page.
  FY2025 is the latest fiscal year and is machine-readable, so no
  fallback year was needed. Exhibits used: A (general-government
  revenue by source, population), B (local-revenue detail:
  property taxes, other local taxes, charges for services), B-2
  (local sales and use taxes), C (maintenance-and-operation
  spending by function), D (capital projects, total applications),
  E (debt service, total applications). Towns in the report are
  out of scope — only the 133 county-equivalents are kept, joined
  on the APA FIPS/locality code.
- **Dataset:** [`data/local_government.csv`](../data/local_government.csv)
  is canonical — one row per locality (133 rows), source URL and
  fiscal year on every row. `data/local_government.json` is
  generated from it. Spending total is defined as Exhibit C
  maintenance-and-operation total + Exhibit D capital-projects
  applications + Exhibit E debt-service applications; capital and
  debt are therefore actual applications (also funded by grants
  and debt proceeds), not just the general-government transfers
  shown in Exhibit A, and enterprise activities (Exhibit F, e.g.
  utilities) are excluded. `capital_education`/`debt_education`
  carry the education portions of Exhibits D/E.
- **Gaps, stated not filled:** as of the amended report, 10 of the
  133 localities had not submitted FY2025 transmittal data —
  Amherst, Caroline, Halifax, King William, and Warren Counties;
  Colonial Heights, Emporia, Franklin, Hopewell, and Manassas Park
  Cities. Their rows carry status `not-reported` with blank
  figures and the site shows them as unavailable, never estimated.
  (Norton City reported late and is included in the amended
  report.) The APA plans a further amended report; updating this
  layer means re-extracting that workbook and shrinking the
  not-reported set in `tools/local_gov_data.py`.
- **Workbook inconsistency, kept visible:** for 11 late-reporting
  counties (Brunswick, Buckingham, Floyd, Isle of Wight, King and
  Queen, Lee, Northumberland, Pulaski, Richmond, Russell, Sussex)
  Exhibit A local revenue exceeds the Exhibit B detail total; both
  are stored as published and the row note says by how much.
- **Local sales tax ≠ local option:** Exhibit B-2 local sales and
  use taxes as reported by the locality can include regional-tax
  returns and additional levies, so they generally exceed the 1%
  local option in `locality_distributions.csv` (Spotsylvania
  FY2025: $30,837,182 reported vs $30,868,150 local option;
  Chesterfield: $103.8M reported vs $79.7M local option, the gap
  being largely the Central Virginia regional return). The
  illustrative allocation uses the local-option figure.
- **Education overlap:** the Exhibit C education function is the
  school division's operating spending reported through the
  locality (Exhibit C-6) — the same dollars the school layer
  breaks down by division function, largely funded by locality
  transfers to the division. Do not add the layers together, and
  neither figure is the state 1% education return.
- **Honesty rule:** the local-option 1% is pooled in the
  locality's general fund. The site's illustrative allocation
  spreads it in the locality's actual spending proportions and
  labels it illustrative — it is not a trace of specific dollars.

## School capital + debt — APA vs VDOE, and additional-tax profiles

- **Dataset:** [`data/school_capital.csv`](../data/school_capital.csv)
  is canonical — one row per locality (133 rows, FY2025);
  `data/school_capital.json` is generated from it and loads lazily
  with the Schools dialog. The validator cross-checks every APA
  figure against `local_government.csv` and every VDOE figure
  against `school_divisions.csv`/`locality_schools.csv`, so the
  layer cannot drift from its sources.
- **Locality books (APA):** education capital projects
  (`capital_education`, Exhibit D) and education debt service
  (`debt_education`, Exhibit E) from the FY2025 amended
  Comparative Report (report 24854). 123 of 133 localities
  reported: $2,221,206,264 capital + $1,430,842,743 debt service.
  The 10 not-reported localities stay blank — missing, never
  zero-filled or estimated.
- **Division books (VDOE):** facilities spending and division-paid
  debt service (Superintendent's Annual Report FY2025 spending by
  function), joined through the locality/division crosswalk. 130
  of 131 divisions reported (Northumberland County did not
  submit): $1,918,932,182.31 facilities + $748,947,702.47
  division-paid debt. 46 divisions report zero debt service
  because the locality pays the school debt directly — that debt
  is excluded from the division books, not absent.
- **Never summed:** the two views overlap (a locality-funded
  project can appear as APA capital and as VDOE facilities; debt
  sits on whichever books pay it). The site shows them side by
  side, separately labeled. The headline per-pupil figure is APA
  capital + debt over division ADM, shown only where the locality
  has its own division; shared divisions get no per-pupil figure
  because their ADM covers both localities. Capital spending is
  lumpy: one year is a snapshot of where a locality sits in its
  building cycle, not a steady-state effort measure.
- **Additional 1% school tax:** eight localities levy it
  (Charlotte, Gloucester, Halifax, Henry, Northampton, Patrick,
  and Pittsylvania Counties and Danville City) under Va. Code
  [§ 58.1-605.1](https://law.lis.virginia.gov/vacode/title58.1/chapter6/section58.1-605.1/):
  referendum-approved, restricted to school construction/
  renovation capital projects including bond financing costs, not
  levied on groceries or essential hygiene products. (Mecklenburg
  County was authorized but never levied; the Historic Triangle
  1% is a different tax.) Cumulative collections through FY2025
  total $119,686,128 — Danville $30,739,149, Henry $22,212,783,
  Gloucester $22,183,901, Halifax $20,857,413, Northampton
  $7,888,115, Pittsylvania $6,753,163 (county-reported, about
  $5,000 above the state record), Patrick $5,926,293, Charlotte
  $3,125,311 — from Virginia Tax records obtained by the Virginia
  Mercury (syndicated at
  [allvirginia.news](https://allvirginia.news/news/virginia-localities-weigh-1-sales-tax-for-school-construction-as-voters-decide-o);
  retrieved 2026-12-11). Collection start fiscal years differ
  (Halifax/Henry FY2021; Charlotte/Gloucester/Northampton/Patrick
  FY2022; Danville FY2023; Pittsylvania FY2024 — Virginia Tax
  Bulletin 23-4 effective dates), so cumulative totals are not
  like-for-like annual rates.
- **Exact FY2025 collections are not open data:** the state
  figures came from a records request, so no per-locality FY2025
  figure is published except Pittsylvania County's
  $3,739,965.71 from its county financial dashboard. The dataset
  leaves the other seven blank and never presents a
  cumulative-minus-prior residual as a year's collections.
- **Referenda and expiries** are from the Virginia Department of
  Elections ballot-question records (per-row
  `referendum_source_url`), with two conflicts resolved from
  primary records: Charlotte County's 2020 ballot said expiry
  August 1, 2050, but the March 8, 2021 amendment to its
  December 14, 2020 sales-tax ordinance changed the expiration to
  June 30, 2040 (the ordinance date is shown, basis labeled);
  Pittsylvania County's November 2, 2021 question (expiry
  September 30, 2051) failed by 23 votes and its November 8,
  2022 question (expiry February 15, 2042) passed — only the
  passed question is the profile. Projects are as reported by the
  Mercury (Halifax's new high school, Gloucester High School's
  renovation, Danville's $88M George Washington High School
  overhaul, Northampton's middle/high complex, and so on).

## Transportation projects — VDOT SYIP FY2027–FY2032

- **Source:** Virginia Department of Transportation (VDOT)
  Six-Year Improvement Program (SYIP) approved projects for
  FY2027–FY2032 (Commonwealth Transportation Board approved June
  2026; the six fiscal years begin July 1, 2026), retrieved
  **December 10, 2026** from the ArcGIS FeatureServer behind the
  data.virginia.gov dataset
  [ste-vdot-syip-apprvd-sum](https://data.virginia.gov/dataset/ste-vdot-syip-apprvd-sum)
  (`SYIP_Approved_Projects`, service last edited October 14,
  2026). Official project list:
  [syip.virginiadot.org](https://syip.virginiadot.org/Pages/allProjects.aspx).
  Fields used: `UPC`, `JURISDICTION_DESC`, `DESCRIPTION`
  (truncated at 60 characters in the source), `RNS_ROUTE_COMMON_NM`
  (cleaned to e.g. `I-95`, `US-1`, `SC-620`), `SCOPE_OF_WORK_DESC`,
  `POOL_PRJ_STATUS_DSC`, `ADMINISTERED_BY_DESC` (VDOT / Locally /
  DRPT / Rail / VPRA / Other), `DISTRICT_CODE_DESC`,
  `CURRENT_PE/RW/CN_ESTIMATE`, `TOTAL_EST_CURRENT`,
  `TOTAL_ALLOCATIONS_CURRENT`, `Y1_Y6_ALLOCATIONS`,
  `TOTAL_EXPEND`, and PE/RW/CN phase dates. `CURRENT_YEAR` is
  2027 and `CURRENT_SYP_DATE` July 1, 2026 on every summary row.
- **Dedupe:** the point summary layer (2,736 projects) and the
  line layer (2,583) overlap; deduplicated by UPC preferring the
  summary layer gives **2,802 unique projects**, 66 of them
  line-layer only (overlapping rows are field-identical).
  63 projects carry negative placeholder UPCs (no project number
  yet); they are kept. The full SYIP is a $28.5B FY2027–FY2032
  program covering more than 4,300 projects including transit
  operating assistance; this dataset is the project-level subset
  VDOT publishes in GIS, and its $41.7B of current estimates is
  total project cost (including prior years, years beyond the
  window, and completed work), not six-year spending.
- **Datasets:** [`data/transportation_projects.csv`](../data/transportation_projects.csv)
  is canonical — one aggregate row per locality (133 rows):
  project count, town/canceled tallies, current estimate by
  phase (PE/RW/CN), cumulative allocations, FY2027–FY2032
  programmed allocations, expenditures to date.
  [`data/transportation_top_projects.csv`](../data/transportation_top_projects.csv)
  holds the eight largest projects by current estimate per
  locality (929 rows; fewer where a locality has fewer), with
  scope, status, administering agency, district, money, and
  phase dates. The raw 2,802 project rows are deliberately not
  committed — aggregate + top-eight caps repo and payload size,
  and the full dataset stays at the source.
  `data/transportation_projects.json` is generated from both
  CSVs. Money is rounded to whole dollars per project before
  summing; blank allocations in the source (121 projects
  cumulative, 41 for Y1–Y6) count as $0, so allocation totals
  are a floor. Cumulative allocations can exceed the current
  estimate after estimate revisions (Spotsylvania: $647.4M
  allocated vs $627.0M estimated).
- **Assignment:** by the published `JURISDICTION_DESC`, with two
  documented translations in `tools/transportation_data.py`:
  independent cities published bare ("Fairfax", "Richmond",
  "Roanoke") map to the city, not the same-named county; and
  225 projects published under an incorporated town map to the
  containing county-equivalent (Christiansburg/Blacksburg →
  Montgomery County, Herndon/Vienna → Fairfax County, Leesburg
  and the other Loudoun towns → Loudoun County, …). Three
  border towns (Belle Haven, Brodnax, Saint Paul; 5 projects)
  are assigned to the first-listed county in Virginia Tax's
  town table, so the other county is undercounted by those.
  A project that physically crosses a locality line but is
  published under one jurisdiction counts only there.
- **Unmapped, listed not dropped:** 125 projects cannot be
  assigned to one locality and are excluded from every locality
  total — district-wide (89: Richmond 38, Lynchburg 14,
  Fredericksburg 10, Northern Virginia 10, Hampton Roads 7,
  Staunton 4, Culpeper 3, Bristol 2, Salem 1),
  multi-jurisdictional MPO (28: Hampton Roads 10, Fredericksburg
  4, Charlottesville 3, Northern Virginia 3, Richmond 3, and
  one each Bristol/Danville/Kingsport/Lynchburg/Tri-Cities),
  statewide (4), and HRT/WAT-DRPT transit (4). Their estimates
  total $7.19B — including the dataset's two largest projects,
  Transform66 Outside the Beltway ($3.03B, Northern Virginia
  district-wide) and the I-64 HRBT expansion ($3.00B,
  multi-jurisdictional Hampton Roads) — so locality totals
  materially undercount regional work, especially in Northern
  Virginia and Hampton Roads. Canceled projects (36) are also
  excluded from counts and totals, tallied per locality.
  Mapped: 2,641 projects, $34.43B estimated, $31.24B cumulative
  allocations, $8.45B programmed FY2027–FY2032, $10.01B
  expended to date. Franklin City is the only locality with no
  assigned projects.
- **Regional authorities:** NVTA/HRTAC/CVTA funding is not a
  field in the dataset — the authorities are named in only a
  handful of project descriptions (NVTA 2, HRTAC 3, CVTA 1) —
  so authority-funded projects cannot be separated from
  state/federal/local funding here. The dialog's separate
  regional-authority section (FY2025 reports/audit, above) is
  therefore labeled do-not-add against these SYIP totals.
- **Honesty rule:** the SYIP is a plan — programmed allocations,
  not actuals or money spent (expenditures to date are carried
  separately, and statuses range from "No Dates Set Yet" to
  "Construction Completed"). Projects are funded from pooled
  Commonwealth Transportation Fund (including the 0.9% state
  sales-tax share), federal, regional, and local sources, so
  no project is "paid by" a locality's sales tax and locality
  totals are not a return on it.

### Expended to date — narrow snapshot (December 11, 2026)

- **What was built:** one section inside the Transportation
  dialog, nothing else — no new map layer, ranking, or annual
  series. Per locality: cumulative `TOTAL_EXPEND` across its
  mapped, currently listed SYIP capital projects, and the
  eight largest projects by expended dollars with the **same
  source row's** `FMS_PE/RW/CN_EXPEND_SUM`,
  `CURRENT_PE/RW/CN_ESTIMATE`, `TOTAL_EST_CURRENT`, and
  `TOTAL_ALLOCATIONS_CURRENT` / `Y1_Y6_ALLOCATIONS`, so
  expended-as-%-of-estimate never joins vintages.
  [`data/transportation_expended_top_projects.csv`](../data/transportation_expended_top_projects.csv)
  is canonical (929 rows); `data/transportation_expended.json`
  is generated and lazy-loaded with the dialog. Money is
  rounded to whole dollars per project; blank source values
  (allocations, phase sums) stay blank, never $0.
- **Snapshot, verified:** re-retrieved **December 11, 2026**
  from the same service edition (last edited October 14,
  2026; 2,736 summary + 2,583 line rows, 2,802 unique UPCs).
  The re-aggregation reproduced every aggregate in
  `transportation_projects.csv` exactly (project counts,
  estimates by phase, allocations, expended — all 133
  localities), so the cumulative is that file's
  `total_expenditures`: **$10,011,007,639** mapped across
  2,641 projects; the top-eight lists sum to $8,849,474,072
  (88.4%). Unmapped district-wide/multi/statewide projects
  hold a further **$3,075,008,037** expended (125 projects,
  including Transform66 and the HRBT expansion) that no
  locality cumulative includes. Example: Spotsylvania County
  cumulative $159,349,078 across 54 projects; largest by
  expended is Mudd Tavern Road (UPC 105464, $23,782,290,
  92.5% of its $25,701,945 estimate, Construction Completed),
  and two of its top eight sit over 100% of estimate
  (101.9%, 101.4%).
- **Living snapshot, completed drop out:** only projects
  currently listed in the SYIP count. Construction-completed
  (330 mapped, $2.50B expended) and waiting-financial-closure
  (303, $2.31B) projects drop out of later SYIP cycles, so a
  locality cumulative is **not** a lifetime total and can
  fall between snapshots. It is date-stamped in the dialog
  for exactly that reason.
- **No annual or fund split:** the source row carries neither
  a year-by-year expended series nor a fund-source split, so
  none is shown or estimated. Expended dollars are mixed
  pooled funds (Commonwealth Transportation Fund, federal,
  regional-authority, local match) — **not sales-tax
  dollars**. Allocations are programmed authority, **neither
  cash spent nor the current estimate**. Highway maintenance
  and operations (the 51% side of the CTF remainder) sit
  outside the SYIP capital program; the section is labeled
  "SYIP capital projects" and maintenance is not in it.
- **Anomalies shown, not cleaned:** 177 mapped projects have
  expended above the current estimate (126 by more than $1,
  101 by more than 1%; 68 of the 929 top-eight rows after
  rounding), 150 expended above cumulative allocations, and
  106 have blank cumulative allocations in the source
  ($431.9M expended; 35 top-eight rows — shown "not
  published", while the aggregate allocation total counts
  blanks as $0 and is a floor). Phase expended sums are blank
  only on $0-expended rows (482 mapped); where present they
  sum to `TOTAL_EXPEND`. Percentages over 100% render as
  published.
- **General Assembly coded actuals — researched, not built:**
  the coded-actuals alternative leaves **69.9% of dollars
  uncoded**, so no choropleth, ranking, or ratio from it
  would be honest. It is documented here only; no modal
  disclosure was added, because a disclosure cannot fix a
  mostly-uncoded denominator.

## Taxable sales — Virginia Tax by locality, CY2022–CY2025

- **Source:** Virginia Department of Taxation, *Taxable Sales
  Data by Locality* annual workbooks, one dataset per calendar
  year on the Virginia Open Data Portal
  ([CY2025](https://data.virginia.gov/dataset/taxable-sales-data-by-locality-year-2025);
  CY2022–CY2024 likewise), retrieved **December 10, 2026**.
  License not specified on the portal; public state data used
  with attribution, same posture as the other layers. The
  Cooper Center page that formerly hosted the series points to
  the portal. Annual files only: the annual workbook is a
  separate computation from the quarterly reports, and combining
  quarters does not yield the annual total. CY2021's file stores
  amounts as formulas, so the series starts CY2022.
- **Definition/timing:** based on all sales-tax receipts received
  by the Department of Taxation — current-period payments plus
  audit settlements for prior periods and inter-locality
  correction transfers; deposit, refund, and bad-check
  adjustments are not reflected. The annual file covers sales
  made in the calendar year as reflected by deposits made
  February 1–January 31, so CY2025 is not aligned with FY2025
  distributions. Amounts are by dealer NAICS business
  classification (the dealer's type, not what was sold; food and
  beverage stores include VA ABC stores, and grocery sales at
  the 1% rate are not separable except by NAICS proxy). Sourcing
  follows the return: locality where the sale occurred, remote/
  use sales where use occurred.
- **Datasets:** [`data/taxable_sales.csv`](../data/taxable_sales.csv)
  is canonical — 133 localities × CY2022–CY2025 (532 rows):
  dealers, reported taxable sales, computed rank (1 = largest),
  per-year source URL.
  [`data/taxable_sales_top_categories.csv`](../data/taxable_sales_top_categories.csv)
  holds the eight largest NAICS classifications per locality for
  CY2025 (1,064 rows). `data/taxable_sales.json` is generated
  from both. Extraction notes and the reconciliation caveat are
  documented in `tools/taxable_sales_data.py`; locality totals
  are each block's final "Total:" row (including its
  miscellaneous/unidentifiable dealers), and category rows plus
  the miscellaneous row sum to it. Locality sums reconcile with
  each workbook's state-sheet Grand Total within ~0.002%
  (CY2025: $139.841B of $139.843B).
- **Honesty rule:** reported taxable sales do **not** reconcile
  with the local-option distributions and must never be
  presented as the base the 1% was charged on. Spotsylvania
  CY2025 reported $2.441B (rank 14/133, 2,017 dealers,
  $16,280/resident on APA FY2025 population) while its FY2025
  local option ($30,868,150) implies a $3.087B base — 1.27×.
  Statewide CY2025 reported $139.8B vs a $187.7B
  distribution-implied base; median locality ratio ≈1.40×.
  Timing, audit settlements, and transfers cannot explain a gap
  that size; the plausible driver is remote-seller/marketplace
  and consumer/business use tax sourced to the destination
  locality but under-captured in the dealer/NAICS report
  (nonstore retailers are only ~$0.96B statewide in the report),
  but that is inference — Virginia Tax publishes no
  reconciliation, and the site says so. Per-resident uses the
  APA FY2025 population from the local-government layer; the
  ten not-reported localities show per-resident unavailable,
  never estimated.

## Boundaries — U.S. Census Bureau

- **Source:** Census Bureau Cartographic Boundary Files 2025,
  `cb_2025_us_county_500k.zip` (1:500,000), from
  https://www2.census.gov/geo/tiger/GENZ2025/shp/cb_2025_us_county_500k.zip
- **Why cartographic boundary files:** they are pre-clipped to the
  shoreline. Raw TIGER/Line county polygons extend into Chesapeake Bay
  and the Atlantic, which would fill in the Bay and visually fuse the
  Eastern Shore (Accomack/Northampton) to the mainland.
- **Processing:** `tools/build_boundaries.py` (Python standard library
  only) filters `STATEFP=51`, groups shapefile rings into
  Polygon/MultiPolygon geometries, simplifies with Douglas–Peucker
  (tolerance 0.0015°, ~150 m), rounds coordinates to 4 decimals (~11 m), and
  writes `data/virginia-localities.geojson` (133 features: 95 counties,
  LSAD 06; 38 independent cities, LSAD 25).
- **License/attribution:** Census TIGER/Line products are not copyrighted
  and are free to use in a product or publication with acknowledgment to
  the U.S. Census Bureau as the source. Boundaries are for statistical
  purposes and are not legal land descriptions.

## Dataset schema (`data/rates.csv`, canonical)

| Column | Meaning |
| --- | --- |
| `locality` | Display name, e.g. `Spotsylvania County`, `Richmond City` |
| `locality_type` | `county` or `city` (independent city) |
| `fips` | 5-digit FIPS/GEOID (`51` + locality code); join key to the GeoJSON |
| `locality_code` | 3-digit Virginia Tax locality code (FIPS suffix) |
| `slug` | URL-safe id used by `?locality=` deep links |
| `region` | `general`, `northern-virginia`, `central-virginia`, `hampton-roads`, `additional-local`, or `historic-triangle` |
| `combined_rate` | Combined general rate, percent |
| `state_rate` / `local_rate` / `regional_rate` / `additional_local_rate` | Components, percent; sum to `combined_rate` |
| `grocery_rate` | Reduced food/hygiene rate, percent (1.0 statewide) |
| `effective_from` | Start of the rate period recorded |
| `source_url` | Official source for the row |
| `checked_at` | Date the row was last verified against the source |

`data/rates.json` is generated from the CSV by `tools/build_data.py` and
must not be edited by hand. The same applies to
`data/fiscal_history.json` (from `data/fiscal_history.csv`); schema and
derivation for the fiscal datasets are in the revenue-amounts section
above.

## Generated web format (canonical vs generated)

The CSVs and `data/virginia-localities.geojson` are the canonical,
human-readable open data. The JSON files the website fetches are
generated artifacts optimized for transfer, and must not be edited
by hand (`tools/build_data.py --check` and `tools/validate_data.py`
fail on drift):

- Tabular datasets ship columnar (`tools/web_format.py`):
  `{columns, rows}` tables instead of repeating key names per row,
  string dictionaries where they measurably shrink the file,
  floats exact at 2 decimals (cents; the encoder raises
  rather than silently rounding a real value), minified to one line. Dotted columns
  (`division.adm`) nest on materialization; nested tables
  (per-locality years/projects/categories) materialize to row
  lists. Each tabular file carries a `format` note describing
  the shape; `map_paths.json` is described in its `description`,
  and `source_metadata.json` is hand-maintained.
  The site indexes tables by slug and materializes only the
  selected locality's row.
- The map draws `data/map_paths.json`: SVG path strings and
  bounding boxes precomputed from the GeoJSON with the same
  Virginia-tuned Albers projection and 1-decimal precision the
  browser previously computed at runtime (`tools/map_paths.py`).
  Geometry is display-only; use the GeoJSON for analysis.
