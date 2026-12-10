"""Checker parser/diff tests on small synthetic fixture HTML.

The fixtures mimic the structure of Virginia Tax's rate table (rate cell
+ locality list, region sub-lists in the 6% row) without committing a
scraped copy of the page. Locality lists are generated from the real
dataset so the unchanged fixture must produce zero diffs.
"""

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

from build_data import load_rows  # noqa: E402
from check_for_updates import (  # noqa: E402
    ParseError,
    compare,
    main,
    normalized_hash,
    parse_rates_page,
)

ROWS = load_rows()
REGION_TITLES = {
    "central-virginia": "Central Virginia",
    "hampton-roads": "Hampton Roads",
    "northern-virginia": "Northern Virginia",
}


def printed_name(locality: str) -> str:
    """How Virginia Tax prints it: bare for Danville/Williamsburg."""
    if locality in ("Danville City", "Williamsburg City"):
        return locality.removesuffix(" City")
    if locality == "Charles City County":
        return "Charles City"
    return locality


def fixture_html(extra_63: str = "", extra_row: str = "", grocery: str = "1%") -> str:
    def names(rate: float) -> str:
        return "".join(
            f"<li>{printed_name(row['locality'])}</li>"
            for row in ROWS
            if row["combined_rate"] == rate and row["region"] == "additional-local"
        )

    def tier_names(rate: float) -> str:
        return "".join(
            f"<li>{printed_name(row['locality'])}</li>"
            for row in ROWS
            if row["combined_rate"] == rate
        )

    region_items = ""
    for slug, title in REGION_TITLES.items():
        members = [
            printed_name(row["locality"]) for row in ROWS if row["region"] == slug
        ]
        region_items += f"<li><strong>{title}</strong><br>{', '.join(members)}</li>"

    return f"""<html><body>
    <table><thead><tr><th>General Sales Tax Rate</th>
    <th>In these locations</th></tr></thead><tbody>
    <tr><td>7%</td><td><ul>{tier_names(7.0)}</ul></td></tr>
    <tr><td>6.3%</td><td><ul>{names(6.3)}{extra_63}</ul></td></tr>
    <tr><td>6%</td><td><ul>{region_items}</ul></td></tr>
    <tr><td>5.3%</td><td><ul><li>Everywhere else</li></ul></td></tr>
    {extra_row}
    </tbody></table>
    <p><a href="/grocery-tax">Grocery Tax</a> (food and personal hygiene
    items) - {grocery} statewide</p>
    </body></html>"""


def test_unchanged_tiers_no_diff():
    parsed = parse_rates_page(fixture_html())
    assert compare(parsed, ROWS) == []
    assert parsed["grocery_rate"] == 1.0
    assert parsed["tiers"]["5.3"] == "everywhere-else"


def test_locality_moving_to_63_detected():
    # Simulate a 2027 additional-local-tax adoption.
    html = fixture_html(extra_63="<li>Spotsylvania County</li>")
    diffs = compare(parse_rates_page(html), ROWS)
    assert any("6.3%" in d and "Spotsylvania County" in d for d in diffs)


def test_new_tier_detected():
    html = fixture_html(
        extra_row="<tr><td>7.3%</td><td><ul><li>Fairfax County</li></ul></td></tr>"
    )
    diffs = compare(parse_rates_page(html), ROWS)
    assert any("new tier" in d and "7.3%" in d for d in diffs)


def test_grocery_change_detected():
    diffs = compare(parse_rates_page(fixture_html(grocery="0%")), ROWS)
    assert any("grocery" in d for d in diffs)


def test_unparseable_page_raises():
    with pytest.raises(ParseError):
        parse_rates_page("<html><body><p>Rates moved elsewhere.</p></body></html>")


def test_hash_ignores_layout_only_changes():
    base = parse_rates_page(fixture_html())
    restyled = parse_rates_page(
        fixture_html().replace("<table>", '<table class="new" style="color:red">')
    )
    assert normalized_hash(base) == normalized_hash(restyled)
    changed = parse_rates_page(fixture_html(extra_63="<li>Spotsylvania County</li>"))
    assert normalized_hash(base) != normalized_hash(changed)


def test_main_exit_codes(tmp_path):
    unchanged = tmp_path / "unchanged.html"
    unchanged.write_text(fixture_html(), encoding="utf-8")
    assert main(["--html-file", str(unchanged)]) == 0

    changed = tmp_path / "changed.html"
    changed.write_text(
        fixture_html(extra_63="<li>Spotsylvania County</li>"), encoding="utf-8"
    )
    out_md = tmp_path / "findings.md"
    assert main(["--html-file", str(changed), "--output-md", str(out_md)]) == 2
    assert "Spotsylvania County" in out_md.read_text(encoding="utf-8")

    broken = tmp_path / "broken.html"
    broken.write_text("<html><body>nothing here</body></html>", encoding="utf-8")
    assert main(["--html-file", str(broken)]) == 4

    missing = tmp_path / "does-not-exist.html"
    assert main(["--html-file", str(missing)]) == 3
