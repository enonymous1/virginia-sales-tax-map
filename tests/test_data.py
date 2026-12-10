"""Dataset integrity: counts, tiers, components, joins, generated sync."""

import json
import sys
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

from build_data import load_rows, render_json  # noqa: E402
from validate_data import validate  # noqa: E402

ROWS = load_rows()
BY_SLUG = {row["slug"]: row for row in ROWS}


def test_exactly_133_localities():
    assert len(ROWS) == 133


def test_county_city_split():
    assert Counter(row["locality_type"] for row in ROWS) == {"county": 95, "city": 38}


def test_tier_counts():
    assert Counter(row["combined_rate"] for row in ROWS) == {
        5.3: 94,
        6.0: 28,
        6.3: 8,
        7.0: 3,
    }


def test_no_duplicates():
    for key in ("fips", "slug", "locality"):
        values = [row[key] for row in ROWS]
        assert len(set(values)) == len(values), key


def test_components_sum_to_combined():
    for row in ROWS:
        total = (
            row["state_rate"]
            + row["local_rate"]
            + row["regional_rate"]
            + row["additional_local_rate"]
        )
        assert round(total, 4) == row["combined_rate"], row["locality"]


def test_base_components_everywhere():
    for row in ROWS:
        assert row["state_rate"] == 4.3, row["locality"]
        assert row["local_rate"] == 1.0, row["locality"]
        assert row["grocery_rate"] == 1.0, row["locality"]


def test_known_localities():
    # Spot checks against the official Virginia Tax tier lists, including
    # the traps: same-name county/city pairs and Mecklenburg staying 5.3.
    expected = {
        "spotsylvania-county": 5.3,
        "mecklenburg-county": 5.3,
        "fairfax-county": 6.0,
        "fairfax-city": 6.0,
        "richmond-city": 6.0,
        "richmond-county": 5.3,
        "charles-city-county": 6.0,
        "franklin-city": 6.0,
        "franklin-county": 5.3,
        "danville-city": 6.3,
        "northampton-county": 6.3,
        "williamsburg-city": 7.0,
        "james-city-county": 7.0,
        "york-county": 7.0,
        "bedford-county": 5.3,
    }
    for slug, rate in expected.items():
        assert BY_SLUG[slug]["combined_rate"] == rate, slug
    assert "bedford-city" not in BY_SLUG


def test_region_membership_counts():
    assert Counter(row["region"] for row in ROWS) == {
        "general": 94,
        "northern-virginia": 9,
        "central-virginia": 8,
        "hampton-roads": 11,
        "additional-local": 8,
        "historic-triangle": 3,
    }


def test_boundary_join_one_to_one():
    geojson = json.loads(
        (REPO_ROOT / "data" / "virginia-localities.geojson").read_text(encoding="utf-8")
    )
    geo_fips = sorted(f["properties"]["geoid"] for f in geojson["features"])
    assert geo_fips == sorted(row["fips"] for row in ROWS)
    for feature in geojson["features"]:
        assert feature["geometry"]["type"] in ("Polygon", "MultiPolygon")


def test_generated_json_in_sync():
    current = (REPO_ROOT / "data" / "rates.json").read_text(encoding="utf-8")
    assert current == render_json(ROWS)


def test_validate_data_clean():
    assert validate() == []
