#!/usr/bin/env python3
"""Generate the website JSON datasets from the canonical sources.

The CSVs and the boundary GeoJSON are the hand-verified sources of
truth (see docs/updating-rates.md and docs/updating-fiscal-data.md).
The JSON files are generated for the website -- columnar/minified
tabular data (tools/web_format.py) and precomputed SVG map paths
(tools/map_paths.py) -- and must never be edited by hand; CI fails
if they drift apart.

Usage:
    python3 tools/build_data.py           # rewrite generated JSON
    python3 tools/build_data.py --check   # fail if generated JSON is stale
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from detail_summary import (  # noqa: E402
    SUMMARY_JSON_PATH,
    render_detail_summary_json,
)
from fiscal_data import (  # noqa: E402
    FISCAL_JSON_PATH,
    LOCALITY_JSON_PATH,
    load_fiscal_rows,
    load_locality_rows,
    render_fiscal_json,
    render_locality_json,
)
from general_fund_data import (  # noqa: E402
    GENERAL_FUND_JSON_PATH,
    load_general_fund_rows,
    render_general_fund_json,
)
from local_gov_data import (  # noqa: E402
    LOCAL_GOV_JSON_PATH,
    load_local_gov_rows,
    render_local_gov_json,
)
from map_paths import MAP_PATHS_JSON_PATH, render_map_paths_json  # noqa: E402
from meals_lodging_data import (  # noqa: E402
    MEALS_LODGING_JSON_PATH,
    load_meals_lodging_rows,
    render_meals_lodging_json,
)
from referenda_data import (  # noqa: E402
    REFERENDA_JSON_PATH,
    load_referenda_rows,
    render_referenda_json,
)
from regional_authorities_data import (  # noqa: E402
    AUTHORITIES_JSON_PATH,
    load_authority_rows,
    load_member_rows,
    load_project_rows,
    render_authorities_json,
)
from school_capital_data import (  # noqa: E402
    SCHOOL_CAPITAL_JSON_PATH,
    load_school_capital_rows,
    render_school_capital_json,
)
from school_data import (  # noqa: E402
    SCHOOL_JSON_PATH,
    load_crosswalk_rows,
    load_division_rows,
    render_school_json,
)
from taxable_sales_data import (  # noqa: E402
    TAXABLE_SALES_JSON_PATH,
    load_taxable_sales_rows,
    load_top_category_rows,
    render_taxable_sales_json,
)
from transportation_data import (  # noqa: E402
    EXPENDED_JSON_PATH,
    TRANSPORTATION_JSON_PATH,
    load_expended_top_rows,
    load_top_project_rows,
    load_transportation_rows,
    render_expended_json,
    render_transportation_json,
)
from web_format import render_web_json  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = REPO_ROOT / "data" / "rates.csv"
JSON_PATH = REPO_ROOT / "data" / "rates.json"

RATE_FIELDS = (
    "combined_rate",
    "state_rate",
    "local_rate",
    "regional_rate",
    "additional_local_rate",
    "grocery_rate",
)


def load_rows(csv_path: Path = CSV_PATH) -> list[dict]:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        for field in RATE_FIELDS:
            row[field] = float(row[field])
    rows.sort(key=lambda r: r["locality"])
    return rows


def render_json(rows: list[dict]) -> str:
    payload = {
        "description": (
            "Virginia general retail sales and use tax rates by locality. "
            "Generated from data/rates.csv by tools/build_data.py; do not edit."
        ),
        "source": "Virginia Department of Taxation (Virginia Tax)",
        "source_url": "https://www.tax.virginia.gov/retail-sales-and-use-tax",
        "checked_at": max(row["checked_at"] for row in rows),
        "localities": rows,
    }
    return render_web_json(payload)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if generated JSON is stale")
    args = parser.parse_args(argv)

    locality_rows = load_locality_rows()
    division_rows = load_division_rows()
    crosswalk_rows = load_crosswalk_rows()
    local_gov_rows = load_local_gov_rows()
    transportation_rows = load_transportation_rows()
    taxable_sales_rows = load_taxable_sales_rows()
    school_capital_rows = load_school_capital_rows()
    rate_rows = load_rows()
    outputs = [
        (JSON_PATH, render_json(rate_rows), "data/rates.csv"),
        (
            MAP_PATHS_JSON_PATH,
            render_map_paths_json(
                {row["fips"]: row["slug"] for row in rate_rows}
            ),
            "data/virginia-localities.geojson",
        ),
        (
            SUMMARY_JSON_PATH,
            render_detail_summary_json(
                locality_rows,
                division_rows,
                crosswalk_rows,
                local_gov_rows,
                transportation_rows,
                taxable_sales_rows,
                school_capital_rows,
            ),
            "canonical layer CSVs (detail counters)",
        ),
        (
            FISCAL_JSON_PATH,
            render_fiscal_json(load_fiscal_rows()),
            "data/fiscal_history.csv",
        ),
        (
            LOCALITY_JSON_PATH,
            render_locality_json(locality_rows),
            "data/locality_distributions.csv",
        ),
        (
            GENERAL_FUND_JSON_PATH,
            render_general_fund_json(load_general_fund_rows()),
            "data/general_fund.csv",
        ),
        (
            LOCAL_GOV_JSON_PATH,
            render_local_gov_json(local_gov_rows),
            "data/local_government.csv",
        ),
        (
            SCHOOL_JSON_PATH,
            render_school_json(division_rows, crosswalk_rows),
            "data/school_divisions.csv + data/locality_schools.csv",
        ),
        (
            SCHOOL_CAPITAL_JSON_PATH,
            render_school_capital_json(school_capital_rows),
            "data/school_capital.csv",
        ),
        (
            TAXABLE_SALES_JSON_PATH,
            render_taxable_sales_json(
                taxable_sales_rows, load_top_category_rows()
            ),
            "data/taxable_sales.csv + "
            "data/taxable_sales_top_categories.csv",
        ),
        (
            AUTHORITIES_JSON_PATH,
            render_authorities_json(
                load_authority_rows(), load_member_rows(),
                load_project_rows()
            ),
            "data/regional_authorities.csv + members/projects",
        ),
        (
            MEALS_LODGING_JSON_PATH,
            render_meals_lodging_json(load_meals_lodging_rows()),
            "data/meals_lodging.csv",
        ),
        (
            REFERENDA_JSON_PATH,
            render_referenda_json(load_referenda_rows()),
            "data/referenda_2026.csv",
        ),
        (
            TRANSPORTATION_JSON_PATH,
            render_transportation_json(
                transportation_rows, load_top_project_rows()
            ),
            "data/transportation_projects.csv + "
            "data/transportation_top_projects.csv",
        ),
        (
            EXPENDED_JSON_PATH,
            render_expended_json(
                transportation_rows, load_expended_top_rows()
            ),
            "data/transportation_projects.csv + "
            "data/transportation_expended_top_projects.csv",
        ),
    ]
    if args.check:
        stale = [
            path
            for path, rendered, _source in outputs
            if not path.exists() or path.read_text(encoding="utf-8") != rendered
        ]
        if stale:
            for path in stale:
                print(
                    f"data/{path.name} is stale; run: python3 tools/build_data.py",
                    file=sys.stderr,
                )
            return 1
        print("generated JSON datasets are in sync with their CSVs")
        return 0
    for path, rendered, _source in outputs:
        path.write_text(rendered, encoding="utf-8")
        print(f"Wrote {path} ({len(rendered):,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
