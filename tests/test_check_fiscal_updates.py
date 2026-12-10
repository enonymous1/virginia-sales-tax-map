"""Fiscal update checker: synthetic xlsx fixtures, index parsing, exits.

Fixtures are built in-test as minimal xlsx (zip + XML) workbooks with
known values — no scraped annual-report copies are committed.
"""

import io
import sys
import zipfile
from decimal import Decimal
from pathlib import Path
from xml.sax.saxutils import escape

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

from build_data import load_rows  # noqa: E402
from check_fiscal_updates import (  # noqa: E402
    EXIT_NEW_REPORT,
    EXIT_OK,
    EXIT_PARSE_FAILURE,
    ParseError,
    main,
    parse_index,
    parse_report,
    proposed_csv_line,
)

RATE_ROWS = load_rows()

TABLE41_HEADERS = [
    "Fiscal Year",
    "General Fund",
    "Commonwealth Transportation Fund",
    "Northern Virginia Region",
    "Hampton Roads Region",
    "Historic Triangle",
    "Central VA Region",
    "Additional Tax Certain Localities",
    "Local Option",
    "Public Education SOQ / Real Estate Property Tax Relief",
    "Total State and Local",
]
# FY2099 invented values; components sum to the total.
TABLE41_VALUES = [
    2099,
    5_000_000_000,
    1_500_000_000,
    400_000_000,
    220_000_000,
    33_000_000,
    190_000_000,
    40_000_000,
    2_000_000_000,
    620_000_000,
    10_003_000_000,
]


def _col(index: int) -> str:
    letters = ""
    index += 1
    while index:
        index, remainder = divmod(index - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters


def build_xlsx(sheets: dict[str, list[list[object]]]) -> bytes:
    """Minimal xlsx with shared strings; rows are lists of str/number/None."""
    shared: list[str] = []
    shared_index: dict[str, int] = {}

    def string_id(text: str) -> int:
        if text not in shared_index:
            shared_index[text] = len(shared)
            shared.append(text)
        return shared_index[text]

    sheet_xml = {}
    for name, rows in sheets.items():
        cells = []
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                if value is None:
                    continue
                ref = f"{_col(c)}{r + 1}"
                if isinstance(value, str):
                    cells.append(f'<c r="{ref}" t="s"><v>{string_id(value)}</v></c>')
                else:
                    cells.append(f'<c r="{ref}"><v>{value}</v></c>')
        sheet_xml[name] = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/'
            'spreadsheetml/2006/main"><sheetData>'
            + "".join(cells)
            + "</sheetData></worksheet>"
        )
    names = list(sheets)
    workbook = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<sheets>"
        + "".join(
            f'<sheet name="{escape(name)}" sheetId="{i + 1}" r:id="rId{i + 1}"/>'
            for i, name in enumerate(names)
        )
        + "</sheets></workbook>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(
            f'<Relationship Id="rId{i + 1}" Type="http://schemas.openxmlformats.org/'
            f'officeDocument/2006/relationships/worksheet" '
            f'Target="worksheets/sheet{i + 1}.xml"/>'
            for i in range(len(names))
        )
        + "</Relationships>"
    )
    shared_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        + "".join(f"<si><t>{escape(text)}</t></si>" for text in shared)
        + "</sst>"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("xl/workbook.xml", workbook)
        archive.writestr("xl/_rels/workbook.xml.rels", rels)
        archive.writestr("xl/sharedStrings.xml", shared_xml)
        for i, name in enumerate(names):
            archive.writestr(f"xl/worksheets/sheet{i + 1}.xml", sheet_xml[name])
    return buffer.getvalue()


def synthetic_report(
    fiscal_year: int = 2099, table41_headers: list[str] | None = None
) -> bytes:
    counties = [r for r in RATE_ROWS if r["locality_type"] == "county"]
    cities = [r for r in RATE_ROWS if r["locality_type"] == "city"]
    assert len(counties) == 95 and len(cities) == 38

    def bare(row: dict) -> str:
        suffix = " County" if row["locality_type"] == "county" else " City"
        return row["locality"].removesuffix(suffix)

    # Every locality gets the same amounts; aggregates are 133x.
    education_each = Decimal("12000000.50")
    local_each = Decimal("15037593.98")  # 133 * = 1,999,999,999.34
    table43: list[list[object]] = [
        ["Table 4.3"],
        [f"Local Sales Tax Distribution - Fiscal Year {fiscal_year}"],
        ["County", "Share of State Tax", "Local Option", "Total Amount"],
    ]
    for row in counties:
        table43.append(
            [
                bare(row),
                float(education_each),
                float(local_each),
                float(education_each + local_each),
            ]
        )
    table43.append(["City", "Share of State Tax", "Local Option", "Total Amount"])
    for row in cities:
        table43.append(
            [
                bare(row),
                float(education_each),
                float(local_each),
                float(education_each + local_each),
            ]
        )
    table43.append(
        [
            "Aggregate",
            float(education_each * 133),
            float(local_each * 133),
            float((education_each + local_each) * 133),
        ]
    )
    headers = table41_headers or TABLE41_HEADERS
    values = list(TABLE41_VALUES)
    values[0] = fiscal_year
    return build_xlsx({"4.1": [headers, values], "4.3": table43})


def test_parse_synthetic_report_extracts_known_values():
    parsed = parse_report(
        synthetic_report(), 2099, "https://example.test/2099.pdf",
        "https://example.test/2099.xlsx", RATE_ROWS,
    )
    row = parsed["row"]
    assert row["fiscal_year"] == 2099
    assert row["general_fund_column"] == 5_000_000_000
    assert row["commonwealth_transportation_fund"] == 1_500_000_000
    assert row["total"] == 10_003_000_000
    assert row["education_return_aggregate"] == Decimal("1596000066.50")
    # Derived: GF column - education; education + SOQ.
    assert row["general_fund_unrestricted"] == Decimal("3403999933.50")
    assert row["k12_total"] == Decimal("2216000066.50")
    assert len(parsed["localities"]) == 133
    slugs = {item["slug"] for item in parsed["localities"]}
    assert "fairfax-county" in slugs and "fairfax-city" in slugs
    line = proposed_csv_line(row)
    assert line.startswith("2099,5000000000,1500000000,")


def test_structure_change_fails_loud():
    headers = list(TABLE41_HEADERS)
    headers[1] = "General Revenue"  # renamed column
    try:
        parse_report(
            synthetic_report(table41_headers=headers), 2099, "", "", RATE_ROWS
        )
    except ParseError as error:
        assert "header" in str(error)
    else:
        raise AssertionError("renamed Table 4.1 header should fail loud")


def test_wrong_year_fails_loud():
    try:
        parse_report(synthetic_report(fiscal_year=2098), 2099, "", "", RATE_ROWS)
    except ParseError:
        pass
    else:
        raise AssertionError("mismatched fiscal year should fail loud")


def test_parse_index_finds_newest():
    html = """
    <a href="/sites/default/files/inline-files/2024-annual-report.pdf">PDF</a>
    <a href="/sites/default/files/inline-files/2024-annual-report.xlsx">Excel</a>
    <a href="/sites/default/files/inline-files/2025-annual-report.pdf">PDF</a>
    <a href="/sites/default/files/inline-files/2025-annual-report.xlsx">Excel</a>
    <a href="/sites/default/files/inline-files/2023-annual-report_1.xlsx">Excel</a>
    """
    reports = parse_index(html)
    assert max(reports) == 2025
    assert reports[2025]["xlsx"].endswith("2025-annual-report.xlsx")
    assert reports[2023]["xlsx"].endswith("2023-annual-report_1.xlsx")
    assert reports[2025]["pdf"].startswith("https://www.tax.virginia.gov/")


def test_parse_index_no_links_fails_loud():
    try:
        parse_index("<html><body>no reports here</body></html>")
    except ParseError:
        pass
    else:
        raise AssertionError("index without report links should fail loud")


def test_main_no_new_report_exit(tmp_path, capsys):
    index = tmp_path / "index.html"
    index.write_text(
        '<a href="/x/2025-annual-report.xlsx">Excel</a>'
        '<a href="/x/2025-annual-report.pdf">PDF</a>',
        encoding="utf-8",
    )
    assert main(["--index-file", str(index)]) == EXIT_OK
    assert "no new report" in capsys.readouterr().out


def test_main_local_xlsx_new_year_exit(tmp_path, capsys):
    report = tmp_path / "2099.xlsx"
    report.write_bytes(synthetic_report())
    code = main(["--xlsx-file", str(report), "--fiscal-year", "2099"])
    assert code == EXIT_NEW_REPORT
    out = capsys.readouterr().out
    assert "Proposed data/fiscal_history.csv row" in out
    assert "Manual verification checklist" in out


def test_main_parse_failure_exit(tmp_path):
    index = tmp_path / "index.html"
    index.write_text("<html></html>", encoding="utf-8")
    assert main(["--index-file", str(index)]) == EXIT_PARSE_FAILURE
