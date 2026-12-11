"""Trust/perf guards: rates-checked date sync + load payload budget.

The stale-date guard has two halves. Mismatch always fails: every
"checked <date>" claim in index.html must equal the newest
checked_at in data/rates.csv, so the page can never claim a fresher
check than the dataset records (or lag behind it). Age fails only
past 120 days: the weekly rate checker already watches for changes,
but the visible "Rates checked" date is the site's trust signal and
should be re-verified by a human at least quarterly even when
nothing changed -- bumping checked_at (after actually re-checking
Virginia Tax) is the fix, not editing the HTML alone. 120 days is
long enough that normal work never trips it, short enough that the
date cannot silently rot for a year.
"""

import csv
import gzip
import re
from datetime import date, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

MAX_CHECKED_AGE_DAYS = 120
# Load set measured ~132.9 KiB gzip after the minimal reorg
# (sticky section nav + entry strip; datasets stay lazy). Cap
# unchanged at 133 KiB: a layer rejoining eager load (or geometry
# regressing to GeoJSON) still fails, and new chrome must trim
# or explicitly re-justify the cap.
LOAD_BUDGET_GZIP_BYTES = 133 * 1024

# Everything fetched for first paint / map render. The full layer
# datasets (schools, local government, transportation, taxable
# sales, distributions, General Fund, school capital) and fiscal
# history are absent:
# they load on dialog open / idle (see assets/app.js LAYERS).
LOAD_SET = [
    "index.html",
    "assets/style.css",
    "assets/app.js",
    "data/rates.json",
    "data/map_paths.json",
    "data/detail_summary.json",
]

LAZY_DATASETS = [
    "data/locality_distributions.json",
    "data/school_context.json",
    "data/local_government.json",
    "data/transportation_projects.json",
    "data/transportation_expended.json",
    "data/taxable_sales.json",
    "data/fiscal_history.json",
    "data/general_fund.json",
    "data/school_capital.json",
    "data/regional_authorities.json",
    "data/referenda_2026.json",
    "data/meals_lodging.json",
]


def _checked_dates_in_html():
    html = (REPO_ROOT / "index.html").read_text(encoding="utf-8")
    found = re.findall(
        r"[Cc]hecked\s*(?:<strong>)?([A-Z][a-z]+ \d{1,2}, \d{4})", html
    )
    return [datetime.strptime(text, "%B %d, %Y").date() for text in found]


def _rates_checked_at():
    with (REPO_ROOT / "data" / "rates.csv").open(
        newline="", encoding="utf-8"
    ) as handle:
        rows = list(csv.DictReader(handle))
    return max(date.fromisoformat(row["checked_at"]) for row in rows)


def test_html_checked_date_matches_rates_csv():
    html_dates = _checked_dates_in_html()
    # Freshness line, sources list, and footer all carry the date.
    assert len(html_dates) >= 3, html_dates
    assert set(html_dates) == {_rates_checked_at()}


def test_rates_checked_date_not_stale():
    checked = _rates_checked_at()
    age = (date.today() - checked).days
    assert age >= 0, f"checked_at {checked} is in the future"
    assert age <= MAX_CHECKED_AGE_DAYS, (
        f"rates last checked {checked} ({age} days ago); re-verify "
        "against Virginia Tax and bump checked_at in data/rates.csv "
        "plus the index.html dates together"
    )


def test_load_payload_within_budget():
    sizes = {
        name: len(gzip.compress((REPO_ROOT / name).read_bytes(), 9))
        for name in LOAD_SET
    }
    total = sum(sizes.values())
    assert total <= LOAD_BUDGET_GZIP_BYTES, (
        f"load set {total} gzip bytes over "
        f"{LOAD_BUDGET_GZIP_BYTES} budget: {sizes}"
    )


def test_lazy_datasets_not_eagerly_loaded():
    app_js = (REPO_ROOT / "assets" / "app.js").read_text(encoding="utf-8")
    # The initial Promise.all fetches only the load-set datasets.
    init_block = app_js.split("await Promise.all([", 1)[1].split("]);", 1)[0]
    for name in LAZY_DATASETS:
        assert name not in init_block, f"{name} rejoined eager load"
    # Each lazy dataset is referenced once, in the LAYERS table
    # (fiscal history is fetched by its idle renderer, also once).
    for name in LAZY_DATASETS:
        assert app_js.count(f'"{name}"') == 1, name
    # Fiscal history refresh stays idle-scheduled, not on init path.
    assert "requestIdleCallback(() => renderFiscalHistory()" in app_js


def test_modal_scroll_trap_css():
    """Inner horizontal scrollers must chain vertical overscroll.

    overflow-x:auto makes computed overflow-y auto, so a plain
    overscroll-behavior:contain on .table-scroll/.flow-scroll
    swallows vertical wheel/touch over diagrams/tables instead of
    chaining to the modal. Split value contains x, chains y.
    Modal/combobox keep full contain; page locks while modal open.
    """
    css = (REPO_ROOT / "assets" / "style.css").read_text(encoding="utf-8")
    assert ".table-scroll, .flow-scroll { overscroll-behavior: contain auto; }" in css
    assert ".combobox-listbox, .modal { overscroll-behavior: contain; }" in css
    assert "html.modal-open, body.modal-open { overflow: hidden; }" in css
    # No blanket contain rule may re-trap the inner scrollers.
    for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        if "overscroll-behavior: contain;" in body:
            assert ".table-scroll" not in selector, selector
            assert ".flow-scroll" not in selector, selector
    app_js = (REPO_ROOT / "assets" / "app.js").read_text(encoding="utf-8")
    assert 'classList.toggle("modal-open"' in app_js


def test_combobox_hidden_always_wins_over_display():
    """[hidden] is the open/closed truth; no display rule may beat it.

    The multicolumn grid selector (.combobox-wide
    .combobox-listbox.is-multicolumn, specificity 0,3,0) outranked
    .combobox-listbox[hidden] (0,2,0), so once the primary menu
    had opened multicolumn, close() set hidden and flipped
    aria-expanded/the chevron but the box stayed painted --
    select, Escape, outside click, and chevron all appeared
    frozen open. Any listbox display rule must either be
    display:none or scoped :not([hidden]).
    """
    css = (REPO_ROOT / "assets" / "style.css").read_text(encoding="utf-8")
    assert ".combobox-listbox[hidden] { display: none; }" in css
    for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        if ".combobox-listbox" not in selector:
            continue
        for value in re.findall(r"display:\s*([a-z-]+)", body):
            if value == "none":
                continue
            assert ":not([hidden])" in selector, (
                f"{selector.strip()} sets display:{value} unscoped; "
                "it can outrank [hidden] and freeze the menu open"
            )


def test_theme_dark_blocks_have_parity():
    """Auto-dark and explicit-dark variable sets must match.

    Explicit Dark on a light OS once missed --compare-stroke, so
    the compare outline rendered light-blue on dark.
    """
    css = (REPO_ROOT / "assets" / "style.css").read_text(encoding="utf-8")

    def variables(block):
        return dict(re.findall(r"(--[a-z-]+):\s*([^;]+);", block))

    auto = css.split("@media (prefers-color-scheme: dark)")[1]
    auto = auto.split(":root[data-theme=\"dark\"]")[0]
    explicit = css.split(":root[data-theme=\"dark\"]")[1].split("}")[0]
    assert variables(auto) == variables(explicit)


def test_js_rate_tiers_match_validator():
    """A new tier must be added to both, or the map paints fallback."""
    app_js = (REPO_ROOT / "assets" / "app.js").read_text(encoding="utf-8")
    validator = (REPO_ROOT / "tools" / "validate_data.py").read_text(
        encoding="utf-8"
    )
    js_tiers = set(re.findall(r'"(\d\.\d)": "rate-', app_js))
    expected = re.search(r"EXPECTED_TIERS = \{([^}]+)\}", validator).group(1)
    validator_tiers = {
        f"{float(rate):.1f}" for rate in re.findall(r"(\d\.\d+):", expected)
    }
    assert js_tiers == validator_tiers
    assert '"rate-unknown"' in app_js  # unknown tier still paints


def test_no_hardcoded_fiscal_year_in_app_prose():
    """FY labels in dialogs/compare derive from data vintages."""
    app_js = (REPO_ROOT / "assets" / "app.js").read_text(encoding="utf-8")
    # Comments may name the current vintage; string literals may not.
    literals = re.findall(r'"([^"\n]*)"|`([^`\n]*)`', app_js)
    offenders = [
        text for pair in literals for text in pair
        if re.search(r"FY20\d\d", text)
    ]
    assert offenders == []


def test_checker_workflows_survive_checker_crash():
    """A crashed checker must still create its tracking issue."""
    workflows = REPO_ROOT / ".github" / "workflows"
    for name in (
        "check-updates.yml", "check-fiscal-updates.yml",
        "check-data-updates.yml", "check-links.yml",
    ):
        text = (workflows / name).read_text(encoding="utf-8")
        assert "if [ ! -f findings.md ]" in text, name
        assert "persist-credentials: false" in text, name
        assert "timeout-minutes:" in text, name
    for name in ("pages.yml", "release.yml"):
        text = (workflows / name).read_text(encoding="utf-8")
        assert "tools/build_data.py --check" in text, name
        assert "persist-credentials: false" in text, name
        assert "timeout-minutes:" in text, name


def test_web_format_guards():
    import sys

    sys.path.insert(0, str(REPO_ROOT / "tools"))
    from web_format import encode_table

    # Flattening collision must raise, not silently drop a value.
    try:
        encode_table([{"a": {"b": 1}, "a.b": 2}])
    except ValueError:
        pass
    else:
        raise AssertionError("flatten collision not detected")
    # A value not exact at 2 decimals must raise, not round silently.
    try:
        encode_table([{"x": 1.234}])
    except ValueError:
        pass
    else:
        raise AssertionError("silent rounding not detected")
    # Float noise at 2 decimals still encodes.
    assert encode_table([{"x": 58392564.56999999}])["rows"] == [[58392564.57]]


def test_modal_focus_trap_and_backdrop_guards():
    app_js = (REPO_ROOT / "assets" / "app.js").read_text(encoding="utf-8")
    assert "setBackgroundInert(backdrop, true)" in app_js
    assert "input:not([disabled])" in app_js
    assert "backdropPress" in app_js
    assert "scrollActiveIntoList" in app_js
    assert "active.scrollIntoView" not in app_js


def test_fiscal_prose_matches_latest_year():
    import csv

    with open(REPO_ROOT / "data" / "fiscal_history.csv", newline="") as handle:
        years = [int(row["fiscal_year"]) for row in csv.DictReader(handle)]
    latest, first = years[-1], years[0]
    index = (REPO_ROOT / "index.html").read_text()
    assert index.count(f"Where it went — FY{latest}") == 7
    assert f"Where it went — FY{latest - 1}" not in index
    assert f"History FY{first % 100}–{latest % 100}" in index
    for name in ("README.md", "docs/data-sources.md"):
        text = (REPO_ROOT / name).read_text()
        assert f"FY{first}–FY{latest}" in text, name
        assert f"FY{first}–FY{latest - 1}" not in text, name
