#!/usr/bin/env python3
"""Check for a new Virginia Tax annual report (fiscal dollar figures).

Fetches the annual-reports index, finds the newest fiscal-year Excel
report, and compares it with data/fiscal_history.csv. If a newer
report exists, downloads the Excel file, parses Tables 4.1 and 4.3
with a stdlib-only xlsx reader, and emits the proposed new CSV row,
per-locality distribution summary, year-over-year diff, and the manual
verification checklist. This is a *watcher*, not an updater: it never
edits data. A human verifies the figures (and refreshes the FY
spending-details sources) before any data change — see
docs/updating-fiscal-data.md.

Exit codes:
    0  no new report (index newest FY == fiscal_history.csv max FY)
    2  new report found and parsed; proposed row needs human review
    3  fetch failure (network/HTTP, after one retry)
    4  parse failure (index/report structure changed; parser attention)

Usage:
    python3 tools/check_fiscal_updates.py [--json] [--output-md PATH]
    python3 tools/check_fiscal_updates.py --index-file index.html  # offline
    python3 tools/check_fiscal_updates.py --xlsx-file 2025.xlsx \
        --fiscal-year 2025                                        # offline
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_data import load_rows  # noqa: E402
from fiscal_data import (  # noqa: E402
    COMPONENT_FIELDS,
    FISCAL_FIELDS,
    derive,
    load_fiscal_rows,
)

INDEX_URL = "https://www.tax.virginia.gov/annual-reports"
USER_AGENT = (
    "virginia-sales-tax-map fiscal update checker "
    "(+https://github.com/enonymous1/virginia-sales-tax-map; "
    "monthly Nov-Feb check for a new annual report, contact via GitHub issues)"
)
TIMEOUT_SECONDS = 30
MAX_RESPONSE_BYTES = 25_000_000

EXIT_OK = 0
EXIT_NEW_REPORT = 2
EXIT_FETCH_FAILURE = 3
EXIT_PARSE_FAILURE = 4

NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}
RID_ATTR = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"

# Table 4.1 header label (normalized) -> fiscal_history.csv field.
TABLE41_LABELS = {
    "general fund": "general_fund_column",
    "commonwealth transportation fund": "commonwealth_transportation_fund",
    "northern virginia region": "northern_virginia",
    "hampton roads region": "hampton_roads",
    "central va region": "central_virginia",
    "historic triangle": "historic_triangle",
    "additional tax certain localities": "additional_local",
    "local option": "local_option",
    "public education soq / real estate property tax relief": "soq",
    "total state and local": "total",
}
REPORT_LINK_RE = re.compile(
    r'href="([^"]*?(\d{4})-annual-report(?:_\d+)?\.(xlsx|pdf))"', re.IGNORECASE
)


class FetchError(Exception):
    pass


class ParseError(Exception):
    pass


def fetch_bytes(url: str) -> bytes:
    """Fetch politely: one retry, clear User-Agent, timeout."""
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
                payload = response.read(MAX_RESPONSE_BYTES + 1)
                if len(payload) > MAX_RESPONSE_BYTES:
                    raise FetchError("response exceeds size cap")
                return payload
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            last_error = error
            if attempt == 0:
                time.sleep(5)
    raise FetchError(f"could not fetch {url}: {last_error}")


def parse_index(html: str, base_url: str = INDEX_URL) -> dict[int, dict[str, str]]:
    """Map fiscal year -> {"pdf": url, "xlsx": url} from the index page."""
    reports: dict[int, dict[str, str]] = {}
    for href, year, kind in REPORT_LINK_RE.findall(html):
        reports.setdefault(int(year), {})[kind.lower()] = urllib.parse.urljoin(
            base_url, href
        )
    if not reports:
        raise ParseError("no annual-report PDF/Excel links found on index page")
    return reports


# --- stdlib xlsx reader -------------------------------------------------


def _column_index(letters: str) -> int:
    index = 0
    for char in letters:
        index = index * 26 + (ord(char) - ord("A") + 1)
    return index - 1


def read_xlsx(data: bytes) -> dict[str, dict[tuple[int, int], object]]:
    """Return {sheet name: {(row, col): value}} with 0-based row/col.

    Values are str for text cells and float for numeric cells. Only the
    cell types Virginia Tax's workbooks use are supported (shared and
    inline strings, numbers); anything else surfaces as its raw text so
    the table parsers fail loud instead of guessing.
    """
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as error:
        raise ParseError(f"not an xlsx (zip) file: {error}") from error
    names = set(archive.namelist())
    for info in archive.infolist():
        if info.file_size > 50_000_000:
            raise ParseError(
                f"xlsx member {info.filename} too large: {info.file_size}"
            )
    shared: list[str] = []
    if "xl/sharedStrings.xml" in names:
        root = ElementTree.fromstring(archive.read("xl/sharedStrings.xml"))  # noqa: S314
        for item in root.findall("m:si", NS):
            shared.append(
                "".join(node.text or "" for node in item.iterfind(".//m:t", NS))
            )
    if "xl/workbook.xml" not in names or "xl/_rels/workbook.xml.rels" not in names:
        raise ParseError("xlsx missing workbook.xml or its relationships")
    workbook = ElementTree.fromstring(archive.read("xl/workbook.xml"))  # noqa: S314
    rels = ElementTree.fromstring(archive.read("xl/_rels/workbook.xml.rels"))  # noqa: S314
    targets = {rel.get("Id"): rel.get("Target") or "" for rel in rels}
    sheets: dict[str, dict[tuple[int, int], object]] = {}
    for sheet in workbook.iterfind(".//m:sheet", NS):
        name = sheet.get("name") or ""
        target = targets.get(sheet.get(RID_ATTR) or "", "")
        if not target.startswith("xl/"):
            target = "xl/" + target.lstrip("/")
        if target not in names:
            raise ParseError(f"sheet {name!r} target {target!r} missing from xlsx")
        root = ElementTree.fromstring(archive.read(target))  # noqa: S314
        cells: dict[tuple[int, int], object] = {}
        for cell in root.iterfind(".//m:c", NS):
            ref = cell.get("r") or ""
            match = re.fullmatch(r"([A-Z]+)(\d+)", ref)
            if not match:
                continue
            row, col = int(match.group(2)) - 1, _column_index(match.group(1))
            inline = cell.find("m:is", NS)
            value_node = cell.find("m:v", NS)
            if inline is not None:
                value: object = "".join(
                    node.text or "" for node in inline.iterfind(".//m:t", NS)
                )
            elif value_node is None or value_node.text is None:
                continue
            elif cell.get("t") == "s":
                try:
                    value = shared[int(value_node.text)]
                except (ValueError, IndexError) as error:
                    raise ParseError(
                        f"bad shared-string index at {name}!{ref}"
                    ) from error
            else:
                try:
                    value = float(value_node.text)
                except ValueError:
                    value = value_node.text
            cells[(row, col)] = value
        sheets[name] = cells
    if not sheets:
        raise ParseError("xlsx contains no sheets")
    return sheets


def _norm(value: object) -> str:
    text = str(value).replace("\n", " ").replace("\xa0", " ")
    text = re.sub(r"[¹²³⁴⁵⁶⁷⁸⁹⁰]+", "", text)  # footnote superscripts
    return re.sub(r"\s+", " ", text).strip().lower()


def _number(value: object, context: str) -> Decimal:
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    raise ParseError(f"expected a number for {context}, found {value!r}")


def parse_table41(
    sheets: dict[str, dict[tuple[int, int], object]], fiscal_year: int
) -> dict[str, int]:
    """Extract the fiscal_year row of Table 4.1 as component dollars."""
    if "4.1" not in sheets:
        raise ParseError(f"no '4.1' sheet (found {sorted(sheets)})")
    cells = sheets["4.1"]
    header_row = None
    columns: dict[str, int] = {}
    for (row, _col), value in sorted(cells.items()):
        if _norm(value) != "fiscal year":
            continue
        found = {}
        for (r, c), cell in cells.items():
            if r != row:
                continue
            field = TABLE41_LABELS.get(_norm(cell))
            if field:
                found[field] = c
        if len(found) == len(TABLE41_LABELS):
            header_row, columns = row, found
            break
    if header_row is None:
        raise ParseError("Table 4.1 header row with all component labels not found")
    year_col = next(
        c for (r, c), v in cells.items() if r == header_row and _norm(v) == "fiscal year"
    )
    for (row, col), value in sorted(cells.items()):
        if col != year_col or row <= header_row:
            continue
        if isinstance(value, (int, float)) and int(value) == fiscal_year:
            result = {}
            for field in COMPONENT_FIELDS:
                amount = _number(
                    cells.get((row, columns[field])),
                    f"Table 4.1 FY{fiscal_year} {field}",
                )
                if amount != amount.to_integral_value():
                    raise ParseError(
                        f"Table 4.1 FY{fiscal_year} {field} not whole dollars: {amount}"
                    )
                result[field] = int(amount)
            return result
    raise ParseError(f"Table 4.1 has no FY{fiscal_year} row")


def parse_table43(
    sheets: dict[str, dict[tuple[int, int], object]], fiscal_year: int
) -> dict:
    """Extract Table 4.3 locality distributions and the aggregate row.

    Layout varies by year (column offset, counties/cities order, header
    split across two rows), so blocks are found by their County/City
    header cell followed by Share-of-State-Tax / Local-Option / Total
    columns, then read down until a Total/Aggregate label or blank.
    Returns {"localities": [(name, type, education, local_option)],
             "aggregate": (education, local_option)} with Decimal dollars.
    """
    if "4.3" not in sheets:
        raise ParseError(f"no '4.3' sheet (found {sorted(sheets)})")
    cells = sheets["4.3"]
    title = " ".join(_norm(v) for v in cells.values() if isinstance(v, str))
    if f"fiscal year {fiscal_year}" not in title:
        raise ParseError(f"Table 4.3 title does not name fiscal year {fiscal_year}")
    blocks = []  # (header_row, name_col, locality_type)
    for (row, col), value in sorted(cells.items()):
        label = _norm(value)
        if label not in ("county", "city"):
            continue
        following = [_norm(cells.get((row, col + offset), "")) for offset in (1, 2, 3)]
        if (
            "state tax" in following[0]
            and following[1] in ("option", "local option")
            and following[2] in ("amount", "total amount")
        ):
            blocks.append((row, col, label))
    if not blocks:
        raise ParseError("Table 4.3 County/City header blocks not found")
    localities: list[tuple[str, str, Decimal, Decimal]] = []
    aggregate: tuple[Decimal, Decimal] | None = None
    for header_row, col, locality_type in blocks:
        row = header_row + 1
        while True:
            name = cells.get((row, col))
            if not isinstance(name, str) or not name.strip():
                break
            label = re.sub(r"\s+", " ", name).strip()
            if label.lower().startswith(("table ", "note", "data source", "local sales")):
                break  # "Table 4.3, continued" header / footnotes end the block
            if label.lower() in ("county", "city"):
                break  # repeated header for the next section
            if label.lower() in ("total counties", "total cities", "aggregate"):
                break
            education = _number(
                cells.get((row, col + 1)), f"Table 4.3 {label} share of state tax"
            )
            local_option = _number(
                cells.get((row, col + 2)), f"Table 4.3 {label} local option"
            )
            localities.append((label, locality_type, education, local_option))
            row += 1
    # The Aggregate row sits below the Total rows, past blank cells in
    # its column, so scan for it independently of the locality blocks.
    for (row, col), value in sorted(cells.items()):
        if isinstance(value, str) and _norm(value) == "aggregate":
            aggregate = (
                _number(cells.get((row, col + 1)), "Table 4.3 aggregate share"),
                _number(cells.get((row, col + 2)), "Table 4.3 aggregate option"),
            )
            break
    if aggregate is None:
        raise ParseError("Table 4.3 Aggregate row not found")
    counts = {
        kind: sum(1 for item in localities if item[1] == kind)
        for kind in ("county", "city")
    }
    if counts != {"county": 95, "city": 38}:
        raise ParseError(f"Table 4.3 locality counts {counts} != 95 counties/38 cities")
    for index, label in ((2, "education return"), (3, "local option")):
        summed = sum(item[index] for item in localities)
        if abs(summed - aggregate[index - 2]) > Decimal("1.00"):
            raise ParseError(
                f"Table 4.3 {label} localities sum to {summed}, "
                f"aggregate says {aggregate[index - 2]}"
            )
    return {"localities": localities, "aggregate": aggregate}


def resolve_localities(parsed43: dict, rate_rows: list[dict]) -> list[dict]:
    """Attach canonical locality name + slug to parsed Table 4.3 rows."""
    by_display = {row["locality"].lower(): row for row in rate_rows}
    resolved = []
    for name, locality_type, education, local_option in parsed43["localities"]:
        display = f"{name} {'County' if locality_type == 'county' else 'City'}"
        match = by_display.get(display.lower())
        if match is None:
            raise ParseError(f"Table 4.3 locality {display!r} not in data/rates.csv")
        resolved.append(
            {
                "locality": match["locality"],
                "slug": match["slug"],
                "education_return": education,
                "local_option": local_option,
            }
        )
    if len({item["slug"] for item in resolved}) != len(resolved):
        raise ParseError("Table 4.3 resolved to duplicate locality slugs")
    return resolved


def parse_report(
    data: bytes,
    fiscal_year: int,
    pdf_url: str,
    excel_url: str,
    rate_rows: list[dict],
) -> dict:
    """Parse one annual-report Excel into a proposed fiscal row + localities."""
    sheets = read_xlsx(data)
    components = parse_table41(sheets, fiscal_year)
    parsed43 = parse_table43(sheets, fiscal_year)
    education, aggregate_local = parsed43["aggregate"]
    if abs(aggregate_local - components["local_option"]) > 1000:
        raise ParseError(
            f"Table 4.3 local-option aggregate {aggregate_local} disagrees with "
            f"Table 4.1 local option {components['local_option']} by over $1,000"
        )
    row: dict = {"fiscal_year": fiscal_year, **components}
    row["education_return_aggregate"] = education
    unrestricted, k12 = derive(row)
    row["general_fund_unrestricted"] = unrestricted
    row["k12_total"] = k12
    row["source_pdf_url"] = pdf_url
    row["source_excel_url"] = excel_url
    row["notes"] = ""
    return {"row": row, "localities": resolve_localities(parsed43, rate_rows)}


def proposed_csv_line(row: dict) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(FISCAL_FIELDS), lineterminator="")
    writer.writerow(
        {
            field: (
                f"{row[field]:.2f}"
                if isinstance(row.get(field), Decimal)
                else row.get(field, "")
            )
            for field in FISCAL_FIELDS
        }
    )
    return buffer.getvalue()


def render_markdown(
    status: str,
    findings: list[str],
    proposed: dict | None = None,
    prior: dict | None = None,
) -> str:
    lines = [
        "## Virginia Tax annual report (fiscal figures) check",
        "",
        f"**Status:** {status}",
        f"**Source index:** {INDEX_URL}",
        "",
    ]
    if findings:
        lines.append("### Findings")
        lines.extend(f"- {finding}" for finding in findings)
        lines.append("")
    if proposed is not None:
        row = proposed["row"]
        lines.extend(
            [
                "### Proposed data/fiscal_history.csv row (verify before use)",
                "",
                "```csv",
                ",".join(FISCAL_FIELDS),
                proposed_csv_line(row),
                "```",
                "",
                f"Per-locality Table 4.3 rows parsed: {len(proposed['localities'])} "
                "(95 counties + 38 cities); education-return and local-option "
                "sums match the report aggregate within $1.",
                "",
            ]
        )
        if prior is not None:
            lines.append(
                f"### Change vs FY{prior['fiscal_year']} in fiscal_history.csv"
            )
            lines.append("")
            for field in (*COMPONENT_FIELDS, "general_fund_unrestricted", "k12_total"):
                old, new = Decimal(prior[field]), Decimal(row[field])
                change = (new - old) / old * 100 if old else Decimal(0)
                lines.append(f"- {field}: {old:,.2f} -> {new:,.2f} ({change:+.1f}%)")
            lines.append("")
    lines.extend(
        [
            "### Manual verification checklist",
            "",
            "- [ ] Open the new report PDF and spot-check Table 4.1 and the "
            "Table 4.3 aggregate against the proposed row; read the Table 4.1 "
            "footnotes for regime changes (new/expired components, rate or "
            "base changes) and record them in the row's `notes`.",
            "- [ ] Append the verified row to `data/fiscal_history.csv` and "
            "the per-locality rows to `data/locality_distributions.csv`; "
            "never let automation edit the data.",
            "- [ ] Run `python3 tools/build_data.py` to regenerate "
            "`data/fiscal_history.json`; update the static fallback figures "
            "in `index.html` (guard test asserts fallback == CSV == JSON).",
            "- [ ] Refresh the FY spending-details sources for the new year: "
            "House Appropriations / DPB budget (General Fund pool), budget "
            "Item 125 (SOQ), VDOT Commonwealth Transportation Fund budget, "
            "NVTA and HRTAC annual reports to the Joint Commission on "
            "Transportation Accountability, CVTA audited financials.",
            "- [ ] Update `docs/definitions.md`, `docs/data-sources.md`, "
            "README dataset table, and CHANGELOG.",
            "- [ ] Run the full gate: validate, build_data --check, ruff, "
            "pytest, node --check; re-shoot screenshots if figures moved "
            "into view; cut a release (rc tag first).",
            "- [ ] Close this issue once the site matches the new report.",
        ]
    )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--output-md", type=Path, help="write findings markdown here")
    parser.add_argument(
        "--index-file", type=Path, help="parse a local index HTML file (offline)"
    )
    parser.add_argument(
        "--xlsx-file", type=Path, help="parse a local report Excel file (offline)"
    )
    parser.add_argument(
        "--fiscal-year", type=int, help="fiscal year of --xlsx-file (required with it)"
    )
    args = parser.parse_args(argv)
    if args.xlsx_file and not args.fiscal_year:
        parser.error("--xlsx-file requires --fiscal-year")

    existing = load_fiscal_rows()
    latest_known = existing[-1]["fiscal_year"] if existing else 0
    prior = existing[-1] if existing else None
    proposed: dict | None = None
    findings: list[str] = []
    try:
        if args.xlsx_file:
            year = args.fiscal_year
            pdf_url = (
                "https://www.tax.virginia.gov/sites/default/files/inline-files/"
                f"{year}-annual-report.pdf"
            )
            proposed = parse_report(
                args.xlsx_file.read_bytes(), year, pdf_url, "", load_rows()
            )
            status = f"parsed local FY{year} report file"
            findings.append(
                f"FY{year} Tables 4.1/4.3 parsed; fiscal_history.csv "
                f"currently ends at FY{latest_known}."
            )
            code = EXIT_OK if year <= latest_known else EXIT_NEW_REPORT
        else:
            html = (
                args.index_file.read_text(encoding="utf-8", errors="replace")
                if args.index_file
                else fetch_bytes(INDEX_URL).decode("utf-8", errors="replace")
            )
            reports = parse_index(html)
            newest = max(reports)
            findings.append(
                f"Newest annual report on index: FY{newest}; "
                f"fiscal_history.csv ends at FY{latest_known}."
            )
            if newest <= latest_known:
                status, code = "no new report", EXIT_OK
            else:
                links = reports[newest]
                if "xlsx" not in links:
                    raise ParseError(f"FY{newest} report has no Excel link on index")
                proposed = parse_report(
                    fetch_bytes(links["xlsx"]),
                    newest,
                    links.get("pdf", ""),
                    links["xlsx"],
                    load_rows(),
                )
                status = f"new FY{newest} annual report found"
                code = EXIT_NEW_REPORT
    except FetchError as error:
        status, findings, code = "fetch failure", [str(error)], EXIT_FETCH_FAILURE
    except (ParseError, OSError) as error:
        status = "parse failure (report/index structure changed)"
        findings, code = [str(error)], EXIT_PARSE_FAILURE

    markdown = render_markdown(status, findings, proposed, prior)
    if args.output_md:
        args.output_md.write_text(markdown, encoding="utf-8")
    if args.json:
        print(
            json.dumps(
                {
                    "status": status,
                    "exit_code": code,
                    "findings": findings,
                    "proposed_row": (
                        proposed_csv_line(proposed["row"]) if proposed else None
                    ),
                },
                indent=2,
            )
        )
    else:
        print(markdown)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
