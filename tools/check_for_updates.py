#!/usr/bin/env python3
"""Check Virginia Tax's published rates against data/rates.csv.

Fetches the official Retail Sales and Use Tax page, parses the general
rate table (tiers + named locality lists + grocery rate), and compares
it with the exceptions recorded in data/rates.csv. This is a *watcher*,
not an updater: it never edits rates.csv. A human verifies the ordinance
and effective date first (see docs/updating-rates.md), because a passed
referendum alone does not change the map until Virginia Tax lists the
new rate.

Exit codes:
    0  no rate-relevant change
    2  rate-relevant change detected
    3  fetch failure (network/HTTP, after one retry)
    4  parse failure (page structure changed; parser needs attention)

A normalized-content hash (SHA-256 of the parsed tier/region/grocery
structure) is always printed when parsing succeeds, so layout-only page
changes — which do not move the hash — are distinguishable from rate
changes, which do.

Usage:
    python3 tools/check_for_updates.py [--json] [--output-md PATH]
    python3 tools/check_for_updates.py --html-file fixture.html  # offline
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_data import load_rows  # noqa: E402

SOURCE_URL = "https://www.tax.virginia.gov/retail-sales-and-use-tax"
LOOKUP_URL = "https://www.tax.virginia.gov/sales-tax-rate-and-locality-code-lookup"
USER_AGENT = (
    "virginia-sales-tax-map update checker "
    "(+https://github.com/enonymous1/virginia-sales-tax-map; "
    "weekly check of published rates, contact via GitHub issues)"
)
TIMEOUT_SECONDS = 20
MAX_RESPONSE_BYTES = 25_000_000

EXIT_OK = 0
EXIT_CHANGE = 2
EXIT_FETCH_FAILURE = 3
EXIT_PARSE_FAILURE = 4

REGION_NAMES = {
    "central virginia": "central-virginia",
    "hampton roads": "hampton-roads",
    "northern virginia": "northern-virginia",
}
RATE_RE = re.compile(r"^(\d+(?:\.\d+)?)%$")
GROCERY_RE = re.compile(
    r"grocery tax.*?(\d+(?:\.\d+)?)%\s*statewide", re.IGNORECASE | re.DOTALL
)


class FetchError(Exception):
    pass


class ParseError(Exception):
    pass


def fetch(url: str = SOURCE_URL) -> str:
    """Fetch the page politely: one retry, clear User-Agent, timeout."""
    if not url.startswith("https://"):
        raise FetchError(f"refusing non-HTTPS URL: {url}")
    last_error: Exception | None = None
    for attempt in range(2):
        request = urllib.request.Request(  # noqa: S310 - HTTPS enforced above
            url, headers={"User-Agent": USER_AGENT}
        )
        try:
            with urllib.request.urlopen(  # noqa: S310 - HTTPS enforced above
                request, timeout=TIMEOUT_SECONDS
            ) as response:
                charset = response.headers.get_content_charset() or "utf-8"
                payload = response.read(MAX_RESPONSE_BYTES + 1)
                if len(payload) > MAX_RESPONSE_BYTES:
                    raise FetchError("response exceeds size cap")
                return payload.decode(charset, errors="replace")
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            last_error = error
            if attempt == 0:
                time.sleep(5)
    raise FetchError(f"could not fetch {url}: {last_error}")


class _RateTableParser(HTMLParser):
    """Collect tables as rows of cells; each cell keeps its <li> items,
    with <strong> text and <br> breaks preserved as separators."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: list[list[list[dict]]] = []
        self._table: list | None = None
        self._row: list | None = None
        self._cell: dict | None = None
        self._item: list[str] | None = None
        self._in_strong = False

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self._table = []
        elif tag == "tr" and self._table is not None:
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = {"text": [], "items": []}
        elif tag == "li" and self._cell is not None:
            self._item = []
        elif tag == "strong" and self._item is not None:
            self._in_strong = True
            self._item.append("\x00STRONG\x00")
        elif tag == "br" and self._item is not None:
            self._item.append("\x00BR\x00")

    def handle_endtag(self, tag):
        if tag == "table" and self._table is not None:
            self.tables.append(self._table)
            self._table = None
        elif tag == "tr" and self._row is not None:
            if self._table is not None and self._row:
                self._table.append(self._row)
            self._row = None
        elif tag in ("td", "th") and self._cell is not None:
            if self._row is not None:
                self._row.append(self._cell)
            self._cell = None
        elif tag == "li" and self._item is not None:
            if self._cell is not None:
                self._cell["items"].append("".join(self._item))
            self._item = None
        elif tag == "strong":
            self._in_strong = False

    def handle_data(self, data):
        if self._cell is not None:
            self._cell["text"].append(data)
        if self._item is not None:
            self._item.append(data)


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


def _split_names(text: str) -> list[str]:
    parts = re.split(r",|\band\b", text)
    return [_clean(part) for part in parts if _clean(part)]


def parse_rates_page(html: str) -> dict:
    """Parse the general-rate table into a normalized structure.

    Returns {"tiers": {rate: [names...] or "everywhere-else"},
             "regions": {region_slug: [names...]},
             "grocery_rate": float}
    Names are as printed on the page; resolution to dataset localities
    happens in compare().
    """
    parser = _RateTableParser()
    parser.feed(html)
    table = None
    for candidate in parser.tables:
        header = " ".join(
            _clean(" ".join(cell["text"])) for row in candidate[:1] for cell in row
        )
        if "General Sales Tax Rate" in header:
            table = candidate
            break
    if table is None:
        raise ParseError("no table with a 'General Sales Tax Rate' header found")

    tiers: dict[str, object] = {}
    regions: dict[str, list[str]] = {}
    for row in table[1:]:
        if len(row) < 2:
            continue
        rate_text = _clean(" ".join(row[0]["text"]))
        match = RATE_RE.match(rate_text)
        if not match:
            continue
        rate = f"{float(match.group(1)):.1f}"
        names: list[str] = []
        everywhere_else = False
        for item in row[1]["items"]:
            if "\x00STRONG\x00" in item:
                strong, _, rest = item.partition("\x00BR\x00")
                region_name = _clean(strong.replace("\x00STRONG\x00", "")).lower()
                region_names = _split_names(rest)
                slug = REGION_NAMES.get(region_name)
                if slug:
                    regions[slug] = sorted(region_names)
                names.extend(region_names)
            else:
                name = _clean(item)
                if name.lower() == "everywhere else":
                    everywhere_else = True
                elif name:
                    names.append(name)
        if everywhere_else and not names:
            tiers[rate] = "everywhere-else"
        elif names:
            tiers[rate] = sorted(names)
        else:
            raise ParseError(f"rate row {rate}% has no locality list")

    if not tiers:
        raise ParseError("rate table found but no rate rows parsed")

    text = _clean(re.sub(r"<[^>]+>", " ", html))
    grocery_match = GROCERY_RE.search(text)
    if not grocery_match:
        raise ParseError("grocery rate line not found")
    grocery_rate = float(grocery_match.group(1))

    return {"tiers": tiers, "regions": regions, "grocery_rate": grocery_rate}


def normalized_hash(parsed: dict) -> str:
    canonical = json.dumps(parsed, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _alias_map(rows: list[dict]) -> dict[str, str]:
    """Map printed name variants to canonical locality display names.

    Virginia Tax prints e.g. "Danville" and "Williamsburg" bare, but
    "Fairfax City"/"Fairfax County" qualified. Unambiguous bare names
    resolve; ambiguous ones (Fairfax, Franklin, Richmond, Roanoke) are
    dropped so a bare printing surfaces as unresolved instead of guessing.
    """
    aliases: dict[str, str | None] = {}
    for row in rows:
        display = row["locality"]
        variants = {display}
        for suffix in (" County", " City"):
            if display.endswith(suffix):
                variants.add(display[: -len(suffix)])
        for variant in variants:
            key = variant.lower()
            if key in aliases and aliases[key] != display:
                aliases[key] = None  # ambiguous
            else:
                aliases[key] = display
    return {k: v for k, v in aliases.items() if v is not None}


def expected_structure(rows: list[dict]) -> dict:
    tiers: dict[str, object] = {}
    for row in rows:
        rate = f"{row['combined_rate']:.1f}"
        if row["region"] == "general":
            tiers[rate] = "everywhere-else"
        else:
            tiers.setdefault(rate, []).append(row["locality"])  # type: ignore[union-attr]
    for value in tiers.values():
        if isinstance(value, list):
            value.sort()
    regions: dict[str, list[str]] = {}
    for row in rows:
        if row["region"] in REGION_NAMES.values():
            regions.setdefault(row["region"], []).append(row["locality"])
    for names in regions.values():
        names.sort()
    return {"tiers": tiers, "regions": regions, "grocery_rate": 1.0}


def compare(parsed: dict, rows: list[dict]) -> list[str]:
    """Return a list of human-readable differences (empty = no change)."""
    aliases = _alias_map(rows)
    diffs: list[str] = []

    def resolve(names: list[str], context: str) -> set[str]:
        resolved = set()
        for name in names:
            canonical = aliases.get(name.lower())
            if canonical is None:
                diffs.append(f"{context}: unrecognized locality name {name!r} on page")
                resolved.add(name)
            else:
                resolved.add(canonical)
        return resolved

    expected = expected_structure(rows)
    parsed_tiers = parsed["tiers"]
    expected_tiers = expected["tiers"]

    for rate in sorted(set(parsed_tiers) | set(expected_tiers)):
        if rate not in expected_tiers:
            diffs.append(f"new tier on page: {rate}% -> {parsed_tiers[rate]}")
            continue
        if rate not in parsed_tiers:
            diffs.append(f"tier missing from page: {rate}% (dataset has it)")
            continue
        page_value = parsed_tiers[rate]
        data_value = expected_tiers[rate]
        if page_value == "everywhere-else" or data_value == "everywhere-else":
            if page_value != data_value:
                diffs.append(
                    f"tier {rate}%: page says {page_value!r}, dataset says {data_value!r}"
                )
            continue
        page_names = resolve(page_value, f"tier {rate}%")  # type: ignore[arg-type]
        data_names = set(data_value)  # type: ignore[arg-type]
        for name in sorted(page_names - data_names):
            diffs.append(f"tier {rate}%: {name} now listed on page, not in dataset")
        for name in sorted(data_names - page_names):
            diffs.append(f"tier {rate}%: {name} in dataset, no longer listed on page")

    for region in sorted(set(parsed["regions"]) | set(expected["regions"])):
        page_names = resolve(parsed["regions"].get(region, []), f"region {region}")
        data_names = set(expected["regions"].get(region, []))
        for name in sorted(page_names - data_names):
            diffs.append(f"region {region}: {name} now listed on page, not in dataset")
        for name in sorted(data_names - page_names):
            diffs.append(f"region {region}: {name} in dataset, no longer listed on page")

    if parsed["grocery_rate"] != expected["grocery_rate"]:
        diffs.append(
            f"grocery rate: page says {parsed['grocery_rate']}%, "
            f"dataset says {expected['grocery_rate']}%"
        )
    return diffs


def render_markdown(status: str, diffs: list[str], digest: str | None) -> str:
    lines = [
        "## Virginia Tax rate update check",
        "",
        f"**Status:** {status}",
        f"**Source:** {SOURCE_URL}",
        f"**Exact-address lookup:** {LOOKUP_URL}",
    ]
    if digest:
        lines.append(f"**Normalized-content hash:** `{digest}`")
    lines.append("")
    if diffs:
        lines.append("### Findings")
        lines.extend(f"- {diff}" for diff in diffs)
        lines.append("")
    lines.extend(
        [
            "### Manual verification checklist",
            "",
            "- [ ] Confirm the change in Virginia Tax's locality rate Excel "
            "file (linked from the source page), not just the summary table.",
            "- [ ] Confirm the ordinance and **effective date** — a passed "
            "referendum alone does not change the map; an approved additional "
            "tax takes effect on the first day of a month at least 120 days "
            "after ordinance adoption.",
            "- [ ] Update `data/rates.csv` (`combined_rate`, components, "
            "`region`, `effective_from`, `checked_at`); never let automation "
            "edit rates.",
            "- [ ] Run `python3 tools/build_data.py` to regenerate "
            "`data/rates.json`.",
            "- [ ] Update expected tier counts in `tools/validate_data.py`, "
            "`tests/test_data.py`, and the `index.html` rates table if tiers "
            "moved; update the checked date.",
            "- [ ] Run the full gate: validate, build_data --check, ruff, "
            "pytest, node --check.",
            "- [ ] Re-shoot screenshots if tiers/colors changed; add a "
            "CHANGELOG entry and cut a release (rc tag first).",
            "- [ ] Close this issue once the map matches Virginia Tax.",
        ]
    )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--output-md", type=Path, help="write findings markdown here")
    parser.add_argument(
        "--html-file", type=Path, help="parse a local HTML file instead of fetching"
    )
    args = parser.parse_args(argv)

    rows = load_rows()
    digest: str | None = None
    try:
        html = (
            args.html_file.read_text(encoding="utf-8", errors="replace")
            if args.html_file
            else fetch()
        )
    except (FetchError, OSError) as error:
        status, diffs, code = "fetch failure", [str(error)], EXIT_FETCH_FAILURE
    else:
        try:
            parsed = parse_rates_page(html)
        except ParseError as error:
            status = "parse failure (page structure changed)"
            diffs, code = [str(error)], EXIT_PARSE_FAILURE
        else:
            digest = normalized_hash(parsed)
            diffs = compare(parsed, rows)
            if diffs:
                status, code = "rate-relevant change detected", EXIT_CHANGE
            else:
                status, code = "no change", EXIT_OK

    markdown = render_markdown(status, diffs, digest)
    if args.output_md:
        args.output_md.write_text(markdown, encoding="utf-8")
    if args.json:
        print(
            json.dumps(
                {"status": status, "exit_code": code, "hash": digest, "diffs": diffs},
                indent=2,
            )
        )
    else:
        print(markdown)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
