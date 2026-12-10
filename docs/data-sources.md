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
- **2027 caveat:** 2026 Virginia law lets every county/city seek voter
  approval for an additional up-to-1% school construction/renovation tax
  (Planning District 8 may also fund transportation). Many referenda were
  held in November 2026; approved taxes take effect by ordinance on the
  first day of a month at least 120 days after adoption. This dataset
  records rates in effect as checked and does not encode referendum
  outcomes or future effective dates. See
  [updating-rates.md](updating-rates.md).

## Revenue amounts — Virginia Tax Annual Reports FY2023–FY2025

- **Source:** Virginia Department of Taxation annual reports for
  [FY2023](https://www.tax.virginia.gov/sites/default/files/inline-files/2023-annual-report.pdf),
  [FY2024](https://www.tax.virginia.gov/sites/default/files/inline-files/2024-annual-report.pdf),
  and
  [FY2025](https://www.tax.virginia.gov/sites/default/files/inline-files/2025-annual-report.pdf)
  (fiscal years ended June 30), Table 4.1 and Table 4.3 in each; other
  years via the
  [annual reports index](https://www.tax.virginia.gov/annual-reports).
- **Used for:** the actual dollar figures in the definitions (on-page
  and [definitions.md](definitions.md)) — FY2025 per-component amounts
  ($9.49B total net state + local collections) and the three-year
  history on the "Inside the state 4.3%" cards (totals $9.23B FY2023,
  $9.24B FY2024, $9.49B FY2025). The unrestricted General Fund figures
  (FY2023 ≈$3.05B, FY2024 ≈$3.18B, FY2025 ≈$3.25B) are derived: each
  report's General Fund column minus that year's 1% education return
  to localities in Table 4.3 (FY2025: $4.81B − $1.56B). K-12 figures
  are the education return plus the Standards of Quality line;
  transportation is the Commonwealth Transportation Fund line. FY2023
  includes state tax on groceries for half the year (eliminated
  January 1, 2023), lifting that year's education/K-12 figure.
  Amounts are net collections and vary yearly; they are context, not
  part of the rate dataset.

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
  (tolerance 0.0015°, ~150 m), rounds coordinates to 5 decimals, and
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
must not be edited by hand.
