"""Site and repo-shape guards: theme control, workflows, docs, links."""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INDEX = (REPO_ROOT / "index.html").read_text(encoding="utf-8")
APP_JS = (REPO_ROOT / "assets" / "app.js").read_text(encoding="utf-8")
STYLE = (REPO_ROOT / "assets" / "style.css").read_text(encoding="utf-8")


def test_theme_picker_light_dark_auto():
    for mode in ("light", "dark", "auto"):
        assert f'data-theme-mode="{mode}"' in INDEX
    # Auto is the default and the stored value is the mode. Standard
    # picker: single top-bar icon button (sun/moon/half-circle, no
    # visible text), dropdown items are icon + visible text label.
    assert 'data-theme-mode="auto" aria-checked="true"' in INDEX
    for label in ("Light", "Dark", "Auto"):
        assert f"<span>{label}</span>" in INDEX
    assert INDEX.count('class="theme-icon"') == 6  # button + menu, 3 modes each
    assert 'data-theme-icon="auto"' in INDEX
    # Auto is the half-circle, never the monitor icon.
    assert INDEX.count('d="M12 3a9 9 0 0 1 0 18z"') == 2
    assert '<rect x="3" y="4" width="18" height="12"' not in INDEX
    assert 'aria-label="Theme: Auto" title="Theme: Auto"' in INDEX
    assert 'role="menuitemradio"' in INDEX
    assert "ArrowDown" in APP_JS and "ArrowUp" in APP_JS
    assert "virginia-sales-tax-map-theme" in INDEX
    assert "virginia-sales-tax-map-theme" in APP_JS
    assert "prefers-color-scheme" in STYLE
    assert 'name="color-scheme" content="light dark"' in INDEX


def test_no_analytics_or_external_assets():
    for text in (INDEX, APP_JS, STYLE):
        assert "googletagmanager" not in text
        assert "google-analytics" not in text
        assert "fonts.googleapis" not in text
    # Only outbound links to official sources; no external scripts/styles.
    assert not re.search(r'<script[^>]+src="https?://', INDEX)
    # Canonical is the one absolute <link>; no external styles/fonts.
    links = re.findall(r'<link[^>]+href="https?://[^"]+"[^>]*>', INDEX)
    assert len(links) == 1 and 'rel="canonical"' in links[0]


def test_external_links_open_in_new_tab():
    # Every external anchor opens in a new tab so the map stays put;
    # internal anchors and data links stay same-tab.
    external = re.findall(r'<a href="https?://[^"]+"[^>]*>', INDEX)
    assert len(external) >= 15
    for anchor in external:
        assert 'target="_blank"' in anchor, anchor
        assert 'rel="noopener noreferrer"' in anchor, anchor
    for anchor in re.findall(r'<a href="(?:#|data/)[^"]*"[^>]*>', INDEX):
        assert 'target="_blank"' not in anchor, anchor
    # Modal-cloned external links get the same treatment in JS.
    assert 'link.target = "_blank"' in APP_JS
    assert 'link.rel = "noopener noreferrer"' in APP_JS


def test_official_sources_linked():
    assert "https://www.tax.virginia.gov/retail-sales-and-use-tax" in INDEX
    assert "sales-tax-rate-and-locality-code-lookup" in INDEX
    assert "December 9, 2026" in INDEX
    assert "not tax" in INDEX  # disclaimer


def test_deep_link_support():
    assert '"locality"' in APP_JS or "'locality'" in APP_JS
    assert "?locality=" in APP_JS


def test_pages_workflow_split_jobs():
    pages = (REPO_ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
    for job in ("validate:", "build:", "deploy:"):
        assert job in pages
    assert "actions/upload-pages-artifact@" in pages
    assert "actions/deploy-pages@" in pages
    # Upload and deploy must not live in the same job.
    build_section = pages.split("build:")[1].split("deploy:")[0]
    assert "upload-pages-artifact" in build_section
    assert "deploy-pages" not in build_section


def test_workflows_doc_names_vendors():
    doc = (REPO_ROOT / "docs" / "workflows.md").read_text(encoding="utf-8")
    for action in (
        "actions/checkout",
        "actions/setup-python",
        "actions/configure-pages",
        "actions/upload-pages-artifact",
        "actions/deploy-pages",
        "softprops/action-gh-release",
    ):
        assert action in doc, action
        assert f"https://github.com/{action}" in doc, action


def test_dependabot_grouped_monthly():
    dependabot = (REPO_ROOT / ".github" / "dependabot.yml").read_text(encoding="utf-8")
    assert "github-actions" in dependabot
    assert "interval: monthly" in dependabot
    assert "groups:" in dependabot


def test_changelog_has_release_heading():
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.search(r"^## 1\.0\.0", changelog, re.M)


def test_definitions_cover_scope_enforcement_and_revenue():
    for heading in (
        "What it applies to",
        "Each component: who sets it and where the money goes",
        "Inside the state 4.3%",
        "Who administers and enforces it",
    ):
        assert heading in INDEX, heading
    for fact in (
        "tangible personal property",
        "1% statewide",
        "4.15%",
        "2.025%",
        "1.375%",
        "0.9%",
        "general fund",
        "70% regional",
        "35% regional",
        "Historic Triangle Marketing Fund",
        "School construction and renovation capital",
        "20th",
        "$100,000",
        "200 or more",
        "Comptroller",
    ):
        assert fact in INDEX, fact
    for section in ("58.1-603", "58.1-605", "58.1-603.1", "58.1-605.1", "58.1-603.2", "58.1-638"):
        assert f"law.lis.virginia.gov/vacode/{section}" in INDEX, section


def test_definitions_doc_linked():
    definitions = (REPO_ROOT / "docs" / "definitions.md").read_text(encoding="utf-8")
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    data_sources = (REPO_ROOT / "docs" / "data-sources.md").read_text(encoding="utf-8")
    assert "docs/definitions.md" in readme
    assert "definitions.md" in data_sources
    for fact in ("2.025%", "Standards of Quality", "Virginia Tax administers"):
        assert fact in definitions, fact


def test_definitions_show_fy2025_dollar_amounts():
    # FY2025 actuals from Virginia Tax Annual Report FY2025, Table 4.1/4.3.
    for figure in (
        "$9.49 billion",
        "≈$6.81B",
        "$1.88B",
        "Northern Virginia $360M",
        "Hampton Roads $201M",
        "Central Virginia $170M",
        "$36.1M",
        "$30.2M",
        "≈ $3.25B",
        "≈ $2.15B",
        "≈ $1.41B",
        "$1.56B",
        "$0.59B",
        "FY2025 actual",
        "July 1, 2024",
        "June 30, 2025",
    ):
        assert figure in INDEX, figure
    assert "2025-annual-report.pdf" in INDEX
    assert "tax.virginia.gov/annual-reports" in INDEX
    # Derivation of the unrestricted General Fund share is explained.
    assert "$4.81B" in INDEX
    # Five-year history on the state cards (FY2021-FY2025).
    for figure in (
        "FY2021 ≈ $2.69B",
        "FY2022 ≈ $2.88B",
        "FY2021 ≈ $1.93B",
        "FY2022 ≈ $2.20B",
        "FY2021 ≈ $1.26B",
        "FY2022 ≈ $1.37B",
        "$7.94B in",
        "$8.81B in FY2022",
        "2021-annual-report.pdf",
        "2022-annual-report.pdf",
        "data/fiscal_history.csv",
        "data/locality_distributions.csv",
        "FY2023 ≈ $3.05B",
        "FY2024 ≈ $3.18B",
        "FY2023 ≈ $2.24B",
        "FY2024 ≈ $2.11B",
        "FY2023 ≈ $1.42B",
        "FY2024 ≈ $1.38B",
        "$9.23B in FY2023",
        "$9.24B in FY2024",
        "2023-annual-report.pdf",
        "2024-annual-report.pdf",
        "eliminated January 1, 2023",
    ):
        assert figure in INDEX, figure
    definitions = (REPO_ROOT / "docs" / "definitions.md").read_text(encoding="utf-8")
    for figure in (
        "$9.49 billion",
        "≈ $3.25B",
        "≈ $2.15B",
        "≈ $1.41B",
        "$1.88B",
        "FY2023 ≈ $3.05B",
        "FY2024 ≈ $2.11B",
        "FY2023 ≈ $1.42B",
    ):
        assert figure in definitions, figure
    assert "2025-annual-report.pdf" in definitions
    assert "2023-annual-report.pdf" in definitions


def test_selection_syncs_all_controls():
    # One shared selection path syncs search box, region, and URL.
    assert 'getElementById("locality-search").value = loc.locality' in APP_JS
    assert "setRegion(loc.region, { zoom: false })" in APP_JS
    assert "history.replaceState" in APP_JS
    # A-Z index removed: no section, list, filter, or dead hooks.
    for gone in ('id="index"', 'id="locality-index"', 'id="index-filter"',
                 'href="#index"', "A–Z index"):
        assert gone not in INDEX, gone
    assert "locality-index" not in APP_JS and "renderIndex" not in APP_JS
    assert ".locality-index" not in STYLE


def test_locality_search_is_custom_combobox_not_datalist():
    # The native datalist popup renders full-height and unstyled in
    # Chrome; the search is a custom combobox (AdminLTE/Bootstrap
    # dropdown + list-group pattern, adapted, no framework import).
    assert "<datalist" not in INDEX
    assert 'list="locality-list"' not in INDEX
    assert '"locality-list"' not in APP_JS
    assert 'role="combobox"' in INDEX
    assert 'aria-expanded="false"' in INDEX
    assert 'aria-controls="locality-listbox"' in INDEX
    assert 'aria-activedescendant=""' in INDEX
    assert 'aria-autocomplete="list"' in INDEX
    assert 'id="locality-listbox" class="combobox-listbox" role="listbox"' in INDEX
    assert 'id="locality-search-status"' in INDEX
    assert "adminlte" not in INDEX.lower()
    assert "bootstrap" not in INDEX.lower()
    # Rows: name + rate chip (tier dot + %) + region, selected check,
    # match highlighting, and a no-matches state.
    for token in (
        "combobox-option",
        "combobox-check",
        "combobox-rate",
        "combobox-dot swatch-",
        "combobox-region",
        "REGION_SHORT_LABELS",
        "<mark>",
        "No localities match",
            'setAttribute("aria-selected", String(selected))',
    ):
        assert token in APP_JS, token
    # Keyboard + dismissal contract.
    for token in (
        '"ArrowDown"',
        '"ArrowUp"',
        '"Home"',
        '"End"',
        '"Enter"',
        '"Escape"',
        '"Tab"',
        "aria-activedescendant",
        "closeLocalityList = primary.close",
        "closeLocalityList();",
        "initCombobox();",
    ):
        assert token in APP_JS, token
    # Menu is anchored under the input, width-matched, capped at
    # ~8 rows with its own scroll — never a full-height popup.
    listbox_css = STYLE.split(".combobox-listbox {")[1].split("}")[0]
    assert "position: absolute" in listbox_css
    assert "left: 0" in listbox_css and "right: 0" in listbox_css
    assert "max-height: calc(8 * 2.75rem" in listbox_css
    assert "overflow-y: auto" in listbox_css
    assert ".combobox { position: relative;" in STYLE.replace("\n  ", " ") or (
        ".combobox {\n  position: relative;" in STYLE
    )
    assert ".combobox-option.is-active" in STYLE
    assert ".combobox-option.is-selected" in STYLE
    # Chevron is a real toggle button inside the field (it was a
    # pointer-events:none span that read as a dead control), and a
    # clear (×) button resets the whole selection state.
    assert 'id="locality-toggle" class="combobox-toggle"' in INDEX
    assert 'aria-label="Show locality list"' in INDEX
    assert 'id="locality-clear" class="combobox-clear"' in INDEX
    assert 'aria-label="Clear selection"' in INDEX
    assert "combobox-chevron\"" not in INDEX
    assert ".combobox-field { position: relative; }" in STYLE
    assert ".combobox-clear[hidden] { display: none; }" in STYLE
    assert 'rotate(180deg)' in STYLE
    for token in (
        "function clearSelection()",
        "syncComboboxClear",
        'toggle.addEventListener("click"',
        'clearButton.addEventListener("click"',
        '"Hide locality list"',
        'window.location.pathname',
    ):
        assert token in APP_JS, token
    # Primary combobox is full-width multicolumn; compare stays
    # single-column. CSS grid breakpoints and JS matchMedia must
    # agree, <=8 results collapse, listbox semantics retained.
    assert 'class="combobox combobox-wide" id="locality-combobox"' in INDEX
    assert ".combobox-wide { width: 100%; }" in STYLE
    assert "grid-template-columns: repeat(3, minmax(0, 1fr))" in STYLE
    assert "grid-template-columns: repeat(2, minmax(0, 1fr))" in STYLE
    assert ".combobox-region-general { display: none; }" in STYLE
    assert 'window.matchMedia("(min-width: 64rem)")' in APP_JS
    assert 'window.matchMedia("(min-width: 48rem)")' in APP_JS
    assert "filtered.length <= 8" in APP_JS
    assert "multicolumn: true" in APP_JS
    assert APP_JS.count("multicolumn: true") == 1
    assert '"ArrowRight" && isOpen && multicolumn' in APP_JS
    assert '"ArrowLeft" && isOpen && multicolumn' in APP_JS
    assert "activeIndex + columnCount()" in APP_JS
    assert "10 * columnCount()" in APP_JS
    # Choosing must not require press+release on the exact same
    # row: a drifting/shifting click silently cancelled and left
    # the menu frozen open. Release chooses the row under the
    # cursor; stale pending presses clear on window mouseup; the
    # trailing click/focus bounce cannot reopen after a choice.
    assert "option === pending" not in APP_JS
    assert "if (pending && option) {" in APP_JS
    assert 'window.addEventListener("mouseup", () => { pendingOption = null; });' in APP_JS
    assert "suppressOpenUntil = Date.now() + 350;" in APP_JS
    assert "Date.now() >= suppressOpenUntil" in APP_JS
    # Cache-busted asset URLs so a stale stylesheet can't strand the
    # new markup unstyled (chevron outside the input).
    assert 'assets/style.css?v=' in INDEX
    assert 'assets/app.js?v=' in INDEX


def test_region_labels_render_above_locality_paths():
    # Dedicated layers in paint order: locality paths first, region
    # labels last, so label text is never covered by a polygon fill.
    assert 'classList.add("locality-layer")' in APP_JS
    assert 'classList.add("region-label-layer")' in APP_JS
    assert APP_JS.index("svg.appendChild(localityLayer)") < APP_JS.index(
        "svg.appendChild(labelLayer)"
    )
    assert "labelLayer.appendChild(text)" in APP_JS
    # Selection raises a path only within the locality layer; appending
    # it to the <svg> would move it after the labels and cover them.
    assert "localityLayer.appendChild(path)" in APP_JS
    assert "svg.appendChild(path)" not in APP_JS
    # Labels never block clicks and carry a halo for legibility.
    label_css = STYLE.split(".region-label {")[1].split("}")[0]
    assert "pointer-events: none" in label_css
    assert "paint-order: stroke" in label_css


def test_horizontal_detail_strip_and_themed_scrollbars():
    # Map full width (capped), detail below as a horizontal strip so
    # selection grows sideways, not down; placeholder keeps footprint.
    layout_css = STYLE.split(".map-layout {")[1].split("}")[0]
    assert "grid-template-columns: minmax(0, 1fr);" in layout_css
    assert "20rem" not in layout_css
    # Map card itself is not sticky (modal headers are, by design).
    assert "position: sticky" not in STYLE.split(".map-card")[1].split("}")[0]
    assert "width: min(100%, 1050px)" in STYLE
    body_css = STYLE.split("#detail-body {")[1].split("}")[0]
    assert "display: grid" in body_css
    assert "1.15fr" in body_css and "1.25fr" in body_css
    assert "#detail-body[hidden] { display: none; }" in STYLE
    assert ".detail-actions {" in STYLE
    assert "grid-column: 1 / -1" in STYLE
    assert "min-height: 29.75rem" in STYLE  # placeholder footprint
    assert ".detail-placeholder {" in STYLE
    assert 'id="detail-placeholder"' in INDEX
    assert '"detail-placeholder").hidden = true' in APP_JS
    assert '"detail-placeholder").hidden = false' in APP_JS
    for cls in ("detail-rate-col", "detail-context", "detail-actions"):
        assert cls in INDEX, cls
    # Actions row holds all five modal buttons.
    actions = INDEX.split('class="detail-actions"')[1].split(
        'class="compare-card"')[0]
    for btn in (
        "received-history-button", "school-button", "local-gov-button",
        "transportation-button", "flow-button",
    ):
        assert btn in actions, btn
    # Thin themed scrollbars everywhere, stable gutter, contained
    # overscroll on menus/modals/tables, both themes define the thumb.
    assert STYLE.count("--scrollbar-thumb:") == 3
    assert "scrollbar-gutter: stable" in STYLE
    assert "scrollbar-width: thin" in STYLE
    assert "scrollbar-color: var(--scrollbar-thumb) transparent" in STYLE
    for sel in (
        "html::-webkit-scrollbar",
        ".combobox-listbox::-webkit-scrollbar-thumb",
        ".modal::-webkit-scrollbar-thumb",
        ".table-scroll::-webkit-scrollbar-thumb",
        ".flow-scroll::-webkit-scrollbar-thumb",
    ):
        assert sel in STYLE, sel
    assert "overscroll-behavior: contain" in STYLE
    # Wide data modals (tables/state cards use the width), prose
    # measure capped, mobile effectively full-width via 92vw.
    assert "max-width: min(92vw, 61.25rem)" in STYLE
    assert STYLE.count("max-width: min(92vw, 67.5rem)") == 2
    assert ".modal p, .modal li, .modal dd { max-width: 72ch; }" in STYLE


def test_map_and_detail_cards_natural_height_and_trimmed_detail():
    assert ".map-card, .detail-card { display: flex; flex-direction: column; }" in STYLE
    # No copy-link control: the URL already tracks the selection, so
    # copying from the address bar is the shareable link.
    assert "Copy link to this locality" not in INDEX
    assert "detail-copy-link" not in INDEX
    assert "detail-copy-link" not in APP_JS
    assert "detail-copy-link" not in STYLE
    assert "clipboard" not in APP_JS
    assert "detail-permalink" not in INDEX
    assert "detail-permalink" not in APP_JS
    # Trimmed detail card: no Region row (the subtitle already says
    # it), locality code is a muted line under the subtitle, and the
    # $100/grocery facts are one compact two-stat row.
    detail = INDEX.split('id="detail"')[1].split('id="referenda"')[0]
    assert 'id="detail-region"' not in detail
    assert "<dt>Region</dt>" not in detail
    assert "detail-region" not in APP_JS
    assert '<p id="detail-fips" class="detail-code" hidden></p>' in detail
    assert detail.index('id="detail-fips"') < detail.index('id="detail-body"')
    assert ".detail-code {" in STYLE
    assert 'class="detail-facts detail-stats"' in detail
    assert "<dt>Tax on $100</dt>" in detail
    assert "<dt>Groceries &amp; hygiene</dt>" in detail
    stats_css = STYLE.split("\n.detail-stats {")[1].split("}")[0]
    assert "grid-template-columns: 1fr 1fr" in stats_css


def test_component_terms_open_explanation_modal():
    # Every breakdown term is a button wired to a definitions row;
    # the modal clones that row (single source, no duplicated copy).
    for key, term in [
        ("state", "4.3% state"),
        ("local", "1.0% local"),
        ("regional", "0.7% regional transportation"),
        ("regional", "0.7% Hampton Roads regional"),
        ("additional", "1.0% additional local tax for school construction/renovation"),
        ("historic", "1.0% Historic Triangle"),
    ]:
        assert (
            f'<button type="button" class="component-pill" '
            f'data-component="{key}"><span class="pill-dot '
        ) in INDEX, term
        assert f"</span>{term}</button>" in INDEX, term
    for key in ("state", "local", "regional", "additional", "historic"):
        assert f'data-component-row="{key}"' in INDEX, key
    assert 'data-component-extra="state"' in INDEX
    # Accessible modal markup.
    assert 'role="dialog"' in INDEX
    assert 'aria-modal="true"' in INDEX
    assert 'aria-labelledby="component-modal-title"' in INDEX
    assert 'id="component-modal-close"' in INDEX
    assert 'aria-label="Close explanation"' in INDEX
    assert 'id="component-modal-full"' in INDEX
    assert "Full definitions" in INDEX
    # Handlers: clone from definitions, new-tab source links,
    # Escape/backdrop close, focus trap + return to opener.
    assert "data-component-row" in APP_JS
    assert "cloneNode(true)" in APP_JS
    assert 'link.target = "_blank"' in APP_JS
    assert 'link.rel = "noopener noreferrer"' in APP_JS
    assert 'event.key === "Escape"' in APP_JS
    assert "event.target === backdrop" in APP_JS
    assert "opener.focus()" in APP_JS
    assert 'event.key !== "Tab"' in APP_JS
    assert '".component-pill"' in APP_JS
    assert "component-link" not in INDEX
    # 12 pills across the four rows, + separators outside the pills.
    assert INDEX.count('class="component-pill"') == 12
    assert INDEX.count('class="pill-plus"') == 8
    assert ".breakdown-pills" in STYLE and "flex-wrap: wrap" in STYLE


def test_spending_details_expandables():
    # One expandable per state card (3) + per non-state component row
    # (local, regional, additional, historic) = 7, all native details.
    assert INDEX.count('class="spending-details"') == 7
    assert INDEX.count("<summary>Where it went — FY2025</summary>") == 7
    flat = " ".join(INDEX.split())
    # Honesty rule: traceability labeled, pooled money not traced,
    # actuals vs appropriations vs plans distinguished.
    for caveat in (
        "Traceability: pooled",
        "no specific sales-tax dollar can be traced",
        "Traceability: distribution is exact",
        "Traceability: dedicated fund, pooled inside it",
        "Traceability: deepest of any component",
        "Traceability: distribution only",
        "Traceability: restricted by law",
        "Traceability: split by law, then pooled",
        "adopted-budget operating figure",
        "cumulative",
        "not FY2025 actuals",
    ):
        assert caveat in flat, caveat
    # Key verified figures.
    for figure in (
        "$34.10B in FY2025",
        "9.5%",
        "43.7%",
        "31.1%",
        "$31.8B",
        "$1,564,222,650",
        "$587,930,000",
        "$8.42B",
        "$10.0B FY2025 budget",
        "51% to highway maintenance",
        "53% construction, 23% mass transit",
        "$636.7M",
        "135 projects",
        "$5.3B of project costs",
        "$244.3M",
        "$185.2M",
        "about $15.1M",
    ):
        assert figure in flat, figure
    # Sources linked (external-link guard covers new-tab attributes).
    for source in (
        "doa.virginia.gov/reports/ACFReport/2025-ACFReport.shtml",
        "rga.lis.virginia.gov/Published/2025/RD451/PDF",
        "budget.lis.virginia.gov/item/2024/1/HB30/introduced/1/125/PDF/",
        "ctf-budget-2025_acc06192024.pdf",
        "syip.virginiadot.org/Pages/reports.aspx",
        "rga.lis.virginia.gov/Published/2025/RD856",
        "rga.lis.virginia.gov/Published/2025/RD554",
        "apa.virginia.gov/local-government/reports/Financial-Reports/22902",
    ):
        assert source in INDEX, source
    # Modal focus trap includes summary and skips hidden details links.
    assert "summary," in APP_JS
    assert "getClientRects" in APP_JS
    # Docs mirror substance + provenance.
    definitions = (REPO_ROOT / "docs" / "definitions.md").read_text(encoding="utf-8")
    data_sources = (REPO_ROOT / "docs" / "data-sources.md").read_text(encoding="utf-8")
    for figure in ("$34.10B", "$31.8B", "$1,564,222,650", "$244.3M", "pooled"):
        assert figure in definitions, figure
    assert "Spending details" in data_sources
    assert "RD856" in data_sources and "RD554" in data_sources


def test_fiscal_fallback_matches_csv_and_json():
    # Static fallback figures in index.html must equal the canonical
    # CSV (and therefore the generated JSON the JS renders from), so a
    # fiscal update that edits only one place fails here.
    import json
    import sys

    sys.path.insert(0, str(REPO_ROOT / "tools"))
    from fiscal_data import format_billions, load_fiscal_rows
    from web_format import decode_payload

    fiscal = load_fiscal_rows()
    latest, prior = fiscal[-1], fiscal[:-1]
    for field in (
        "general_fund_unrestricted",
        "k12_total",
        "commonwealth_transportation_fund",
    ):
        amount = re.search(
            rf'data-fiscal-amount="{field}">([^<]+)<small>([^<]+)</small>', INDEX
        )
        assert amount, field
        assert amount.group(1).strip() == f"≈ {format_billions(latest[field])}"
        assert f"FY{latest['fiscal_year']} actual" in amount.group(2)
        history = re.search(rf'data-fiscal-history="{field}">([^<]+)<', INDEX)
        assert history, field
        expected = " · ".join(
            f"FY{row['fiscal_year']} ≈ {format_billions(row[field])}" for row in prior
        )
        assert re.sub(r"\s+", " ", history.group(1)).strip() == expected
    totals = re.search(r"data-fiscal-totals>(.*?)</span>", INDEX, re.DOTALL)
    assert totals
    parts = [
        f"{format_billions(row['total'])} in FY{row['fiscal_year']}" for row in fiscal
    ]
    expected_totals = f"{', '.join(parts[:-1])}, and {parts[-1]}"
    assert re.sub(r"\s+", " ", totals.group(1)).strip() == expected_totals
    payload = decode_payload(json.loads(
        (REPO_ROOT / "data" / "fiscal_history.json").read_text(encoding="utf-8")
    ))
    assert payload["fiscal_years"][-1]["total"] == latest["total"]
    assert "data/fiscal_history.json" in APP_JS
    assert "renderFiscalHistory" in APP_JS


def test_locality_received_panel():
    # Markup lives inside the detail body (hidden until selection),
    # with the honesty caveats and source/dataset links.
    assert 'id="detail-received"' in INDEX
    assert 'id="received-title"' in INDEX
    assert "What this locality received" in INDEX
    # Card labels are short (no wrap); the state-1%/own-1% detail
    # stays in the history dialog's explanation.
    assert "<td>Education return</td>" in INDEX
    assert "<td>Local option</td>" in INDEX
    assert "Education return (state 1%)" not in INDEX
    assert "Local option (own 1%)" not in INDEX
    assert "school-age population" in INDEX
    assert "not based on sales collected in this locality" in INDEX
    assert "sales sourced here, paid into its general fund" in INDEX
    assert "Table 4.3" in INDEX
    assert 'href="data/locality_distributions.csv"' in INDEX
    # JS loads the generated JSON and renders on the single selection
    # path, so click/search/index/keyboard/deep link all show it.
    assert "data/locality_distributions.json" in APP_JS
    assert "renderReceived(loc)" in APP_JS
    assert "loadDistributions()" in APP_JS
    assert "What ${loc.locality} received" in APP_JS
    # History lives in a modal, not an inline expanding details in the
    # detail card (expansion stretched the map card).
    assert 'id="received-history-button"' in INDEX
    assert ">History FY21–25</button>" in INDEX
    assert "FY2021–FY2024 history &amp; how this works" not in INDEX
    assert 'id="history-modal-backdrop"' in INDEX
    assert 'aria-labelledby="history-modal-title"' in INDEX
    assert 'id="history-modal-close"' in INDEX
    detail = INDEX.split('id="detail"')[1].split('id="referenda"')[0]
    assert "<details" not in detail
    assert 'id="received-history"' not in detail
    assert "history-modal-title" in APP_JS
    assert "received-history-button" in APP_JS


def test_school_layer():
    # Compact counters + button in the detail card; full school
    # context in a wider modal (card was just trimmed, don't bloat it).
    assert 'id="school-counters"' in INDEX
    assert 'id="school-button"' in INDEX
    assert ">Schools &amp; spending</button>" in INDEX
    assert 'id="school-modal-backdrop"' in INDEX
    assert 'aria-labelledby="school-modal-title"' in INDEX
    assert 'id="school-modal-close"' in INDEX
    detail = INDEX.split('id="detail"')[1].split('id="referenda"')[0]
    assert 'id="school-modal-body"' not in detail
    # JS loads generated JSON, renders on the selection path, and the
    # illustrative allocation carries its honesty label.
    assert "data/school_context.json" in APP_JS
    assert "renderSchools(loc)" in APP_JS
    assert "loadSchools()" in APP_JS
    assert "Illustrative, not earmarked" in APP_JS
    assert "pooled in the division budget" in APP_JS
    assert "shared division" in APP_JS
    assert 'href="data/school_divisions.csv"' in INDEX
    assert 'href="data/locality_schools.csv"' in INDEX
    # Payroll panel: both wage tiers labeled, base-pay caveat and
    # remainder reconciliation present, never division pay for BLS rows.
    assert "Estimated payroll by role (base pay, before benefits)" in APP_JS
    assert "statewide" in APP_JS and "not this division's pay scale" in APP_JS
    assert "Everything else" in APP_JS
    assert "FTE, not headcount" in APP_JS
    assert "BLS OEWS May 2025, Virginia" in APP_JS
    assert "Payroll estimate unavailable" in APP_JS


def test_local_gov_layer():
    # Compact line + button in the detail card; full local-government
    # context in a modal mirroring the school layer.
    assert 'id="local-gov-counters"' in INDEX
    assert 'id="local-gov-button"' in INDEX
    assert ">Local government</button>" in INDEX
    assert 'id="local-gov-modal-backdrop"' in INDEX
    assert 'aria-labelledby="local-gov-modal-title"' in INDEX
    assert 'id="local-gov-modal-close"' in INDEX
    detail = INDEX.split('id="detail"')[1].split('id="referenda"')[0]
    assert 'id="local-gov-modal-body"' not in detail
    # JS loads generated JSON, renders on the selection path, and the
    # honesty labels travel with it: pooled general fund, education
    # overlap with the school layer, unavailable never estimated.
    assert "data/local_government.json" in APP_JS
    assert "renderLocalGov(loc)" in APP_JS
    assert "loadLocalGov()" in APP_JS
    assert "pooled in the locality's general fund" in APP_JS
    assert "Education overlaps the school" in APP_JS
    assert "Do not" in APP_JS and "add the two layers together" in APP_JS
    assert "not reported to the state auditor yet" in APP_JS
    assert "shown as unavailable rather than" in APP_JS
    assert 'href="data/local_government.csv"' in INDEX
    assert "comparative-reports/24854" in INDEX


def test_transportation_layer():
    # Compact line + button in the detail card; counters and the
    # top-eight projects in a modal mirroring the other layers.
    assert 'id="transportation-counters"' in INDEX
    assert 'id="transportation-button"' in INDEX
    assert ">Transportation projects</button>" in INDEX
    assert 'id="transportation-modal-backdrop"' in INDEX
    assert 'aria-labelledby="transportation-modal-title"' in INDEX
    assert 'id="transportation-modal-close"' in INDEX
    detail = INDEX.split('id="detail"')[1].split('id="referenda"')[0]
    assert 'id="transportation-modal-body"' not in detail
    # JS loads generated JSON, renders on the selection path, escapes
    # external project descriptions, and carries the honesty labels:
    # plan not actuals, pooled funding, unassigned multi-locality
    # projects, canceled excluded.
    assert "data/transportation_projects.json" in APP_JS
    assert "renderTransportation(loc)" in APP_JS
    assert "loadTransportation()" in APP_JS
    assert "escapeHtml(project.description)" in APP_JS
    assert "A plan, not actuals" in APP_JS
    assert "programmed allocations" in APP_JS
    assert "pooled sources" in APP_JS
    assert "paid by" in APP_JS and "sales tax" in APP_JS
    assert "not in these totals" in APP_JS
    assert "canceled projects are excluded" in APP_JS
    assert "no projects assigned in the dataset" in APP_JS
    assert 'href="data/transportation_projects.csv"' in INDEX
    assert 'href="data/transportation_top_projects.csv"' in INDEX
    assert "syip.virginiadot.org/Pages/allProjects.aspx" in INDEX
    assert "data.virginia.gov/dataset/ste-vdot-syip-apprvd-sum" in INDEX

    # Expended-to-date section: narrow snapshot inside the same
    # dialog, lazy dataset, honesty labels pinned.
    assert "data/transportation_expended.json" in APP_JS
    assert "renderExpendedSection" in APP_JS
    assert "loadTransportationExpended()" in APP_JS
    section = APP_JS.split("function renderExpendedSection")[1].split(
        "function renderTransportationModal")[0]
    for marker in (
        "Expended to date — SYIP capital projects",
        "snapshot December 11, 2026",
        "Cumulative expended, mapped projects",
        "% of estimate",
        "living snapshot, not a",
        "drop out of later SYIP cycles",
        "neither cash spent nor the current estimate",
        "mixed pooled funds",
        "not sales-tax dollars",
        "no annual split and no fund-source",
        "maintenance and operations",
        "outside the SYIP capital program",
        "not published",
        "transportation_expended_top_projects.csv",
    ):
        assert marker in section, marker
    # No GA coded-actuals choropleth/rank/ratio was built.
    assert "coded actuals" not in APP_JS
    assert 'href="data/transportation_expended_top_projects.csv"' in INDEX
    assert 'href="data/transportation_expended.json"' in INDEX
    assert "December 11, 2026" in INDEX


def test_taxable_sales_layer():
    assert 'id="taxable-sales-counters"' in INDEX
    assert 'id="taxable-sales-button"' in INDEX
    assert ">Taxable sales</button>" in INDEX
    assert 'id="taxable-sales-modal-backdrop"' in INDEX
    assert 'aria-labelledby="taxable-sales-modal-title"' in INDEX
    assert 'id="taxable-sales-modal-close"' in INDEX
    detail = INDEX.split('id="detail"')[1].split('id="referenda"')[0]
    assert 'id="taxable-sales-modal-body"' not in detail
    assert "data/taxable_sales.json" in APP_JS
    assert "renderTaxableSales(loc)" in APP_JS
    assert "loadTaxableSales()" in APP_JS
    # Honesty labels: reported not base, under-capture, no multiply-out.
    assert "Reported sales, not the" in APP_JS
    assert "under-captured here" in APP_JS
    assert "won't multiply out to the local-option dollars" in APP_JS
    assert "retail" in APP_JS and "gravity" in APP_JS
    assert "Per-resident is unavailable" in APP_JS
    assert 'href="data/taxable_sales.csv"' in INDEX
    assert 'href="data/taxable_sales_top_categories.csv"' in INDEX
    assert "taxable-sales-data-by-locality-year-2025" in INDEX
    # Compare table carries the summary taxable-sales rows.
    assert "Reported taxable sales (CY" in APP_JS
    assert "Taxable sales per resident" in APP_JS


def test_follow_hundred_flow():
    # Button in the detail card; Sankey + text table in a modal.
    assert 'id="flow-button"' in INDEX
    assert ">Follow $100</button>" in INDEX
    assert 'id="flow-modal-backdrop"' in INDEX
    assert 'aria-labelledby="flow-modal-title"' in INDEX
    assert 'id="flow-modal-close"' in INDEX
    detail = INDEX.split('id="detail"')[1].split('id="referenda"')[0]
    assert 'id="flow-modal-body"' not in detail
    # Statutory splits exact; pooled stages labeled illustrative.
    assert "renderFlow(loc)" in APP_JS
    assert "State General Fund 2.025%" in APP_JS
    assert "K-12 schools 1.375%" in APP_JS
    assert "State transportation 0.9%" in APP_JS
    assert "NVTA regional projects" in APP_JS
    assert "GRTC transit" in APP_JS
    assert "Historic Triangle Marketing Fund" in APP_JS
    assert "School construction & renovation capital only" in APP_JS
    assert "Illustrative — pooled" in APP_JS
    assert "specific dollar can be traced past the pool" in APP_JS
    # Accessible equivalent: diagram is role=img with a text summary
    # and every flow is repeated in a table.
    assert 'role="img"' in APP_JS
    assert "Every flow, in text" in APP_JS
    assert "flow-table" in APP_JS
    assert ".flow-diagram" in STYLE and ".flow-label" in STYLE


def test_bottom_accordions():
    # Definitions/sources collapse AdminLTE-FAQ style (native
    # details); How each rate is built stays visible (not in an accordion).
    for aid in ("definitions-what", "definitions-components",
                "definitions-state-split", "definitions-admin",
                "definitions-cities", "definitions-2027", "sources-details"):
        assert f'<details class="accordion-item" id="{aid}">' in INDEX, aid
    # Referenda + meals/lodging panels fold the same way, collapsed
    # by default (no open attribute), headline counts in summary.
    for aid, note in (
            ("referenda-details", "47 voted"),
            ("meals-lodging-details", "Meals 82 reported")):
        assert (f'<details class="accordion-item panel-accordion" '
                f'id="{aid}">') in INDEX, aid
        assert note in INDEX, note
    assert INDEX.count('class="accordion-item"') == 7
    assert INDEX.count("accordion-item panel-accordion") == 2
    assert 'id="accordion-expand-all"' in INDEX
    assert 'id="accordion-collapse-all"' in INDEX
    assert "Expand all" in INDEX and "Collapse all" in INDEX
    how = INDEX.split('id="how-rates-work"')[1].split('id="referenda"')[0]
    assert "accordion-item" not in how
    # JS: expand/collapse, hash auto-open, print expand/restore.
    for hook in ("accordion-expand-all", "accordion-collapse-all",
                 "hashchange", "openAccordionFor", "beforeprint", "afterprint"):
        assert hook in APP_JS, hook
    # Expand/Collapse all scope to definitions+sources only; print
    # still expands every accordion (items()).
    assert 'el.closest("#definitions, #sources")' in APP_JS
    # Chevron affordance + full-row summary in CSS.
    assert ".accordion-item > summary::after" in STYLE
    assert ".accordion-item[open] > summary::after" in STYLE


def test_seo_and_social_meta():
    canonical = "https://enonymous1.github.io/virginia-sales-tax-map/"
    assert f'<link rel="canonical" href="{canonical}">' in INDEX
    assert '<meta name="description"' in INDEX
    for prop in ("og:type", "og:title", "og:description", "og:url",
                 "og:image", "og:image:width", "og:image:height",
                 "og:image:alt"):
        assert f'property="{prop}"' in INDEX, prop
    assert f'property="og:url" content="{canonical}"' in INDEX
    assert f'property="og:image" content="{canonical}assets/og-image.png"' in INDEX
    assert 'name="twitter:card" content="summary_large_image"' in INDEX
    assert 'name="twitter:image"' in INDEX
    assert INDEX.count('name="theme-color"') == 2  # light + dark
    assert "<title>Virginia Sales Tax Map" in INDEX
    assert '<html lang="en">' in INDEX
    assert 'rel="icon"' in INDEX
    # OG image is a real 1200x630 PNG (IHDR dimensions).
    import struct

    png = (REPO_ROOT / "assets" / "og-image.png").read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", png[16:24])
    assert (width, height) == (1200, 630)
    # 404 preserves locality deep links; robots/sitemap point at the
    # canonical URL; Pages build ships all three.
    not_found = (REPO_ROOT / "404.html").read_text(encoding="utf-8")
    assert "locality" in not_found and "/virginia-sales-tax-map/" in not_found
    assert 'name="robots" content="noindex"' in not_found
    robots = (REPO_ROOT / "robots.txt").read_text(encoding="utf-8")
    assert f"Sitemap: {canonical}sitemap.xml" in robots
    sitemap = (REPO_ROOT / "sitemap.xml").read_text(encoding="utf-8")
    assert f"<loc>{canonical}</loc>" in sitemap
    pages = (REPO_ROOT / ".github" / "workflows" / "pages.yml").read_text(
        encoding="utf-8"
    )
    assert "cp index.html 404.html robots.txt sitemap.xml _site/" in pages


def _css_vars(block):
    return dict(re.findall(r"(--[\w-]+):\s*(#[0-9a-f]{6});", block))


def _luminance(hex_color):
    channels = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        for c in channels
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(a, b):
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_accessibility_guards():
    # Skip links past the map (detail + definitions).
    assert 'class="skip-link" href="#detail"' in INDEX
    assert ".skip-link:focus-visible" in STYLE
    # Legend label needs a role to be exposed; layer chips expose state.
    assert 'id="legend" role="group"' in INDEX
    # Referenda layer toggle only (rates starts pressed); the region
    # highlight is a native select now, not aria-pressed chips.
    assert INDEX.count('aria-pressed="false"') == 1
    assert '<label for="region-highlight">Highlight</label>' in INDEX
    assert '<select id="region-highlight">' in INDEX
    assert INDEX.count('<option value=') == 7
    assert 'region-chips' not in INDEX and 'region-chips' not in STYLE
    assert 'region-chips' not in APP_JS
    assert 'getElementById("region-highlight")' in APP_JS
    assert 'setRegion(event.target.value, { announce: true })' in APP_JS
    assert 'aria-pressed="true"' in INDEX
    assert 'setAttribute("aria-pressed"' in APP_JS
    # Concise live announcement instead of the whole detail panel.
    assert 'id="detail-live" class="sr-only" aria-live="polite"' in INDEX
    assert 'id="detail" aria-live' not in INDEX
    assert "combined general sales tax rate." in APP_JS
    # Reduced motion respected in JS scrolling and CSS.
    assert "prefers-reduced-motion: reduce" in APP_JS
    assert "scrollBehavior()" in APP_JS
    assert 'behavior: "smooth"' not in APP_JS
    assert "@media (prefers-reduced-motion: reduce)" in STYLE
    # 44px-class targets for primary controls.
    assert STYLE.count("min-height: 2.75rem") >= 4
    # Table headers scoped.
    assert INDEX.count('scope="col"') >= 7
    # Contrast: text/muted/accent/focus >= 4.5:1 on bg+surface in
    # both themes; control borders >= 3:1; ramp luminance falls
    # monotonically as the rate rises in both themes.
    light = _css_vars(STYLE.split(":root {")[1].split("}")[0])
    dark = _css_vars(STYLE.split(':root[data-theme="dark"] {')[1].split("}")[0])
    for theme in (light, dark):
        for fg in ("--text", "--muted", "--accent", "--focus"):
            for bg in ("--bg", "--surface"):
                assert _contrast(theme[fg], theme[bg]) >= 4.5, (fg, bg)
        for bg in ("--bg", "--surface"):
            assert _contrast(theme["--border-strong"], theme[bg]) >= 3.0
        ramp = [_luminance(theme[f"--rate-{tier}"])
                for tier in ("53", "60", "63", "70")]
        assert ramp == sorted(ramp, reverse=True), ramp


def test_map_does_not_trap_page_scrolling():
    # Plain wheel must scroll the page; only Ctrl/Cmd+wheel (incl.
    # trackpad pinch) zooms the map. One-finger touch scrolls the
    # page (pan-y), two-finger pinch/pan is handled in pointer events.
    wheel = APP_JS.split('svg.addEventListener("wheel"')[1].split("});")[0]
    assert "if (!event.ctrlKey && !event.metaKey) return;" in wheel
    assert wheel.index("ctrlKey") < wheel.index("preventDefault")
    assert "touch-action: pan-y;" in STYLE
    assert "touch-action: none" not in STYLE
    assert "const pointers = new Map();" in APP_JS
    assert 'addEventListener("pointercancel"' in APP_JS
    assert "Ctrl+scroll, pinch" in INDEX


def test_review_accessibility_and_polish():
    # Focus moves to the detail heading on search/keyboard select.
    assert 'id="detail-name" tabindex="-1"' in INDEX
    assert "focusDetail" in APP_JS
    assert 'getElementById("detail-name")' in APP_JS
    # Roving tabindex: one map tab stop, arrows/Home/End move.
    assert 'path.setAttribute("tabindex", "-1")' in APP_JS
    assert "setMapRoving" in APP_JS
    for key in ("ArrowRight", "ArrowLeft", "Home", "End", "PageDown"):
        assert key in APP_JS
    # Skip links past the map.
    assert 'class="skip-link" href="#detail"' in INDEX
    assert 'class="skip-link" href="#definitions"' in INDEX
    # Theme menu: keyboard open focuses the checked item.
    assert "openMenu(event.detail === 0)" in APP_JS
    assert "openMenu(true)" in APP_JS
    # Jargon glossed at point of use.
    assert "students`" in APP_JS
    assert " ADM`" not in APP_JS
    assert "Transportation plan ${plan}" in APP_JS  # years derive from data
    assert "Census FIPS code" in APP_JS
    assert "UPC is VDOT" in APP_JS
    # Freshness + disclaimer near the tagline, hint under controls.
    assert 'class="freshness"' in INDEX
    assert "Rates checked December 9, 2026" in INDEX
    assert 'class="select-hint"' in INDEX
    # Highlight select + live announcement of the highlighted count.
    assert 'id="region-status" class="sr-only" aria-live="polite"' in INDEX
    assert "localities highlighted" in APP_JS or "highlighted." in APP_JS
    # Sticky modal headers (title + close stay while scrolling).
    assert INDEX.count('class="modal-header"') == 8
    assert ".modal-header {" in STYLE
    assert "position: sticky;" in STYLE.split(".modal-header {")[1].split("}")[0]
    # Touch targets >= 40px for combobox buttons.
    assert "min-height: 2.5rem" in STYLE
    # Bad deep link feedback.
    assert 'id="deep-link-notice"' in INDEX
    assert "couldn't find a locality" in APP_JS
    # External links announce the new tab to screen readers.
    assert "annotateExternalLinks" in APP_JS
    assert "(opens in new tab)" in APP_JS
    # Duplicate headings deduped.
    assert "<h3>Local government</h3>" not in INDEX
    assert "<h3>Sources &amp; datasets</h3>" not in INDEX
    # Mobile: action buttons above context counters.
    mobile = STYLE.split("@media (max-width: 860px)")[1]
    assert ".detail-actions { order: 3; }" in mobile
    assert ".detail-context { order: 4; }" in mobile
    # Cache-bust bumped with the markup/JS/CSS changes.
    assert "style.css?v=20261211q" in INDEX
    assert "app.js?v=20261211q" in INDEX


def test_performance_lazy_layers():
    # Detail counters ship in the compact summary; the four full
    # layer datasets load lazily on dialog open (prefetched on
    # hover/focus), never eagerly in init -- that eager load plus
    # building every dialog body on selection was the scroll/modal
    # lag. Guard the shape so it cannot regress silently.
    assert "data/detail_summary.json" in APP_JS
    assert 'rel="preload" href="data/rates.json"' in INDEX
    assert 'rel="preload" href="data/map_paths.json"' in INDEX
    # The GeoJSON is the canonical download, not a load-set fetch.
    assert 'rel="preload" href="data/virginia-localities.geojson"' not in INDEX
    assert "data/virginia-localities.geojson" not in APP_JS
    assert 'rel="preload" href="data/detail_summary.json"' in INDEX
    init = APP_JS.split("async function init()")[1].split("renderLegend()")[0]
    for eager in ("loadDistributions()", "loadSchools()",
                  "loadLocalGov()", "loadTransportation()"):
        assert eager not in init
    select = APP_JS.split("function selectLocality(")[1].split(
        "function clearSelection()")[0]
    for modal_render in ("renderFlow(loc)", "renderSchoolModal",
                         "renderLocalGovModal", "renderTransportationModal"):
        assert modal_render not in select
    # Dialogs render on open, cache per locality, and surface
    # loading/error/retry states.
    assert "initLazyModal" in APP_JS
    assert "modalBodyCache" in APP_JS
    assert "prefetchLayers(layers)" in APP_JS
    assert "modal-loading" in APP_JS and "modal-retry" in APP_JS
    # Combobox rows build once and toggle; no innerHTML rebuild of
    # the listbox per keystroke.
    assert "function buildRows()" in APP_JS
    assert "listbox.innerHTML" not in APP_JS
    # Off-screen panels/dialog tables skip layout/paint.
    assert "content-visibility: auto" in STYLE
    assert ".combobox-option[hidden]" in STYLE


def test_compare_two_localities():
    # Compare button in the detail strip opens a panel with a second
    # combobox (same factory as the primary search); the pair is a
    # shareable ?locality=a&compare=b deep link with bad-param
    # notices, swap/clear, and distinct map outlines.
    assert 'id="compare-button"' in INDEX
    assert 'aria-controls="compare-panel"' in INDEX
    assert 'id="compare-panel"' in INDEX
    assert 'id="compare-search"' in INDEX
    assert 'role="combobox"' in INDEX.split('id="compare-search"')[1][:400]
    assert 'id="compare-swap"' in INDEX
    assert 'id="compare-clear-button"' in INDEX
    assert "function createCombobox(" in APP_JS
    assert "function initCompare()" in APP_JS
    assert "function renderCompare()" in APP_JS
    assert 'params.set("compare", compareSlug)' in APP_JS
    assert "comparison locality called" in APP_JS
    assert "can't be compared with itself" in APP_JS
    assert "already the selected locality" in APP_JS
    # Distinct outline: dashed blue vs solid selected.
    assert "path.locality.is-compare" in STYLE
    assert "stroke-dasharray" in STYLE
    assert "--compare-stroke" in STYLE
    # Compare reads only rates + the compact summary: no lazy layer
    # loads are triggered by rendering the comparison.
    compare = APP_JS.split("function renderCompare()")[1].split(
        "function syncCompareMap()")[0]
    for lazy in ("loadLayer", "loadSchools", "loadLocalGov",
                 "loadTransportation", "loadDistributions", "fetch("):
        assert lazy not in compare
    # Table covers rate/components, received, schools, local
    # government, transportation, and a difference column.
    for label in ("Combined general rate", "Rate components",
                  "Tax on $100", "Groceries & hygiene",
                  "Total received", "year total received",
                  "Sales tax per pupil",
                  "Operating spending per pupil",
                  "Total spending", "Spending per resident",
                  "Programmed projects", "Programmed allocations",
                  "Difference"):
        assert label in compare, label


def test_history_sparkline():
    import json

    # Modal chart (total area + education/local lines, zero baseline,
    # labeled endpoints, min/max + trend in caption/aria) with the
    # table as text equivalent; small total sparkline in the detail
    # strip from the compact summary's yearly totals.
    assert 'id="history-chart"' in INDEX
    assert 'id="received-spark"' in INDEX
    assert "function renderHistoryChart(" in APP_JS
    assert "function renderReceivedSpark(" in APP_JS
    assert "Zero baseline; exact amounts in the table below." in APP_JS
    assert "lowest total" in APP_JS and "highest" in APP_JS
    assert "history-legend" in APP_JS
    assert "--spark-education" in STYLE and "--spark-local" in STYLE
    assert ".spark-area" in STYLE
    import sys

    sys.path.insert(0, str(REPO_ROOT / "tools"))
    from web_format import decode_payload

    summary = decode_payload(json.loads(
        (REPO_ROOT / "data" / "detail_summary.json").read_text(encoding="utf-8")
    ))
    assert "yearly_totals" in summary["description"]
    for entry in summary["localities"].values():
        received = entry["received"]
        assert len(received) == 6
        yearly = received[5]
        assert len(yearly) == received[4] == 5
        assert abs(sum(yearly) - received[3]) < 0.01
        assert abs(yearly[-1] - (received[1] + received[2])) < 0.01
    spotsy = summary["localities"]["spotsylvania-county"]["received"][5]
    assert round(spotsy[0] / 1e6, 1) == 51.0
    assert round(spotsy[-1] / 1e6, 1) == 61.4


def test_general_fund_dialog():
    # Opener in the state card details (delegated, so the cloned
    # component-modal copy works too), lazy dataset, audited vs
    # cash denominators labeled, pro-rata slice illustrative and
    # never "paid for".
    assert "data-general-fund-open" in INDEX
    assert 'id="general-fund-modal-backdrop"' in INDEX
    assert 'aria-labelledby="general-fund-modal-title"' in INDEX
    assert 'id="general-fund-modal-close"' in INDEX
    assert "data/general_fund.json" in APP_JS
    assert "renderGeneralFundModal" in APP_JS
    assert "generalFundBarRows" in APP_JS
    assert "Illustrative pro-rata share" in APP_JS
    assert "Denominator: audited" in APP_JS
    assert "Denominator: preliminary" in APP_JS
    assert "gf-bar" in STYLE
    assert "modalStack" in APP_JS  # stacked Escape closes one
    # The slice is never said to have paid for a program.
    gf = APP_JS.split("renderGeneralFundModal")[1].split(
        "initGeneralFundModal")[0]
    assert "paid for" not in gf
    assert "pooled" in gf and "illustrative" in gf.lower()
    for caveat in ("Income tax dominates", "pass-through",
                   "rebate is not in these totals",
                   "Adopted is not actual"):
        assert caveat in gf, caveat


def test_school_capital_section_and_profiles():
    # Lazy dataset wired into the Schools dialog; APA vs VDOE views
    # separately labeled and never summed; not-reported missing
    # never zero; additional-tax profile with cumulative totals and
    # the exact-FY2025-not-open-data caveat.
    assert "data/school_capital.json" in APP_JS
    assert "renderSchoolCapitalSection" in APP_JS
    assert '"schoolCapital"' in APP_JS
    section = APP_JS.split("renderSchoolCapitalSection")[1].split(
        "function renderSchoolModal")[0]
    assert "School capital &amp; debt" in section
    assert "per pupil" in section
    assert "locality's books" in section
    assert "division's books" in section
    assert "Two views, never added" in section
    assert "never as zero" in section
    assert "lumpy" in section
    assert "Additional 1% school tax profile" in section
    assert "cumulatively" in section
    assert "not published as open data" in section
    assert "school_capital.csv" in section
    assert "school_capital.csv" in INDEX
    # Compare rows ride the detail summary, cumulative row only when
    # a compared locality levies the additional tax.
    assert "School capital + debt (locality books)" in APP_JS
    assert "Additional 1% school tax, cumulative thru" in APP_JS



def test_regional_authority_section():
    # Lazy dataset wired into the Transportation dialog; SYIP
    # do-not-add labeling, split bar with text percentages,
    # distributions/top projects, HT tourism card via slug map.
    assert "data/regional_authorities.json" in APP_JS
    assert "renderRegionalAuthoritySection" in APP_JS
    assert '"regionalAuthorities"' in APP_JS
    assert 'layers: ["transportation", "transportationExpended", "regionalAuthorities"]' in APP_JS
    section = APP_JS.split("renderRegionalAuthoritySection")[1].split(
        "function renderTransportationModal")[0]
    assert "Do not add" in section
    assert "authority-split" in section
    assert "Revenue split" in section
    assert "distribution</dt>" in section
    assert "authority portion vs total" in section
    assert "regional_authorities.csv" in section
    assert "authority-split" in STYLE
    for marker in ("regional_authorities.csv", "RD554", "RD856",
                   "RD963", "22902", "do not add"):
        assert marker in INDEX, marker


def test_referenda_tracker_layer():
    # Toggle + section + table + timeline, as-of and the
    # authorized/adopted/collecting separation in static text.
    assert 'data-map-layer="rates"' in INDEX
    assert 'data-map-layer="referenda"' in INDEX
    assert 'id="referenda"' in INDEX
    assert 'id="referenda-rows"' in INDEX
    assert "December 11, 2026" in INDEX
    assert "Authorized ≠ adopted ≠ collecting" in INDEX
    assert "47 localities" in INDEX
    assert "15 passed, 32 failed" in INDEX
    assert "April 6, 2027" in INDEX
    assert "data/referenda_2026.csv" in INDEX
    # Pattern+color, never color alone: SVG patterns in JS and
    # matching legend swatches in CSS, both themes via variables.
    for status in ("adopted", "pending", "unknown", "failed",
                   "scheduled", "none"):
        assert f"ref-{status}" in APP_JS, status
        assert f".swatch-ref-{status}" in STYLE, status
        assert f"--ref-{status}:" in STYLE, status
    assert "ensureRefPatterns" in APP_JS
    assert "IntersectionObserver" in APP_JS
    # Current-rate choropleth unchanged: rates stay the default.
    assert 'let mapLayer = "rates"' in APP_JS


def test_meals_lodging_layer():
    # Detail rows + $50/$150 calculator, panel with worked
    # examples, blank-never-zero and town-overlay honesty text.
    assert 'id="meals-lodging"' in INDEX
    assert 'id="meals-lodging-counters"' in INDEX
    assert "Blank means not reported, never zero" in INDEX
    assert "82 reported and 51 not reported" in INDEX
    for marker in ("$55.65", "$174.45", "$56.50", "$170.00",
                   "58.1-3833", "58.1-1743", "October 1, 2022",
                   "Clifton, Herndon, or Vienna",
                   "data/meals_lodging.csv"):
        assert marker in INDEX, marker
    assert "data/meals_lodging.json" in APP_JS
    assert "renderMealsLodging" in APP_JS
    assert "not reported (blank is never zero)" in APP_JS
    assert "split " in APP_JS and "unverified" in APP_JS
    # Lazy: dataset is not preloaded for first paint.
    assert 'rel="preload" href="data/meals_lodging.json"' not in INDEX


def test_minimal_reorg_nav_order_and_entries():
    # Reader order: core explanation before reference panels.
    order = [INDEX.index(f'id="{sid}"') for sid in (
        "map-section", "how-rates-work", "referenda",
        "meals-lodging", "definitions", "sources")]
    assert order == sorted(order), order
    # Header-integrated sticky nav (title/nav/theme one bar;
    # mobile pins only the nav row via negative top offset),
    # intro tagline/freshness non-sticky, print hides nav+theme.
    nav = INDEX.split('class="section-nav"')[1].split("</nav>")[0]
    for href in ("#map-section", "#how-rates-work", "#referenda",
                 "#meals-lodging", "#definitions", "#sources"):
        assert f'href="{href}"' in nav, href
    assert 'aria-label="Page sections"' in INDEX
    nav_css = STYLE.rsplit("\n.section-nav {", 1)[1].split("}")[0]
    assert "overflow-x: auto" in nav_css
    assert "flex-wrap" not in nav_css  # never a two-row block
    header_css = STYLE.split(".site-header {")[1].split("}")[0]
    assert "position: sticky" in header_css
    assert "top: -3.45rem" in STYLE  # mobile: nav row only pinned
    assert INDEX.index('class="section-nav"') < INDEX.index("</header>")
    assert INDEX.index('class="site-intro"') > INDEX.index("</header>")
    assert "scroll-margin-top: 4rem" in STYLE
    assert ".section-nav, .theme-picker { display: none; }" in STYLE
    # One shared button class: explore strip, detail, compare, and
    # definitions openers all match (no gf/flow duplicates, no
    # stray margin-top misalignment).
    assert "gf-open" not in INDEX and "flow-open" not in INDEX
    assert ".gf-open" not in STYLE and ".flow-open" not in STYLE
    assert INDEX.count('class="action-button"') == 12
    # Scrollspy is IntersectionObserver-only (no scroll listener),
    # nav clicks open folded panels even on a repeat hash.
    assert "initSectionNav" in APP_JS
    assert "IntersectionObserver" in APP_JS
    assert 'addEventListener("scroll"' not in APP_JS
    assert "aria-current" in APP_JS
    # GF + Follow $100 surfaced in How each rate is built; the
    # second Follow opener explains itself with no locality picked.
    how = INDEX.split('id="how-rates-work"')[1].split('id="referenda"')[0]
    assert "explore-strip" in how
    assert 'class="action-button"' in how
    assert "data-general-fund-open" in how
    assert 'id="flow-button-how"' in how
    assert 'buttonIds: ["flow-button", "flow-button-how"]' in APP_JS
    assert "needs a locality" in APP_JS
    # Detail buttons grouped Money / Locality with labels.
    actions = INDEX.split('class="detail-actions"')[1].split(
        'class="compare-card"')[0]
    assert 'aria-label="Money"' in actions
    assert 'aria-label="Locality"' in actions
    assert actions.index("Money") < actions.index("flow-button")
    assert actions.index("Locality") < actions.index("school-button")
    assert actions.index("compare-button") < actions.index("Locality")
