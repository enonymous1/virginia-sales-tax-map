#!/usr/bin/env python3
"""Columnar web-JSON encoding for the generated website datasets.

The canonical open data stays human-friendly: CSVs for the tabular
layers and GeoJSON for boundaries (see docs/data-sources.md). The
JSON files the *website* fetches are generated artifacts, so they
use a compact columnar shape instead of repeating every key name
133 times:

    {"columns": ["slug", "locality", ...],
     "rows": [["accomack-county", "Accomack County", ...], ...],
     "dict": {"5": ["general", "northern-virginia", ...]}}

- ``dict`` maps a column index (as a string) to a string dictionary;
  cells in that column are dictionary indices (null stays null).
  Only applied where it measurably shrinks the file.
- Dotted column names (``division.adm``) nest one level when a row
  is materialized, which is how the schools layer flattens its
  division object into columns.
- A cell that is itself a ``{columns, rows}`` table materializes to
  a list of row objects (per-locality year/project/category lists).
- ``keyed_by`` marks a table that came from a slug-keyed object;
  ``key_in_row`` says whether the key column was already a field of
  each row (kept) or was inserted from the object key (dropped on
  decode).
- Floats must already be exact at 2 decimals (cents / hundredths);
  integral floats become ints. A value that would actually change
  when rounded raises instead of silently corrupting -- callers
  round derived values (e.g. per-resident) explicitly first.

assets/app.js carries the matching row materializer; it indexes
tables by slug and materializes only the selected locality's row.
decode_payload() here is the Python twin, used by the tests to
assert the generated files round-trip to the canonical values.
Zero dependencies: stdlib only, like every tool in this repo.
"""

from __future__ import annotations

import json
from decimal import Decimal

FORMAT_NOTE = (
    "Columnar web format (generated; canonical open data is the "
    "CSV/GeoJSON): localities/fiscal_years are {columns, rows} "
    "tables, dict maps a column index to a string dictionary "
    "(cells are indices), dotted columns nest, nested tables "
    "materialize to row-object lists. See tools/web_format.py."
)


def _round(value):
    if isinstance(value, Decimal):
        value = float(value)
    if isinstance(value, float):
        rounded = round(value, 2)
        # Tolerate float-arithmetic noise (58392564.56999999) but
        # never silently change a real value.
        if abs(value - rounded) > 1e-6:
            raise ValueError(
                f"value {value!r} is not exact at 2 decimals; "
                "round it explicitly at the source"
            )
        if rounded == int(rounded):
            return int(rounded)
        return rounded
    return value


def _flatten(row: dict, prefix: str = "") -> dict:
    flat = {}
    for key, value in row.items():
        if "." in key:
            raise ValueError(f"dotted key would collide on decode: {key!r}")
        name = f"{prefix}{key}"
        if isinstance(value, dict):
            if not value:
                raise ValueError(f"empty dict would vanish: {name!r}")
            for flat_name, flat_value in _flatten(
                value, f"{name}."
            ).items():
                if flat_name in flat:
                    raise ValueError(
                        f"flattened key collision: {flat_name!r}"
                    )
                flat[flat_name] = flat_value
        else:
            if name in flat:
                raise ValueError(f"flattened key collision: {name!r}")
            flat[name] = value
    return flat


def _encode_cell(value):
    if isinstance(value, list) and value and all(
        isinstance(item, dict) for item in value
    ):
        return encode_table(value)
    if isinstance(value, list):
        return [_encode_cell(item) for item in value]
    if isinstance(value, dict):
        return {key: _encode_cell(item) for key, item in value.items()}
    return _round(value)


def encode_table(rows: list[dict]) -> dict:
    """List of row dicts -> {columns, rows[, dict]} table."""
    flat_rows = [_flatten(row) for row in rows]
    columns: list[str] = []
    for row in flat_rows:
        for key in row:
            if key not in columns:
                columns.append(key)
    table_rows = [
        [_encode_cell(row.get(column)) for column in columns]
        for row in flat_rows
    ]
    dictionaries = {}
    for index in range(len(columns)):
        cells = [row[index] for row in table_rows]
        if not cells or not all(
            cell is None or isinstance(cell, str) for cell in cells
        ):
            continue
        distinct = sorted({cell for cell in cells if cell is not None})
        if len(distinct) < 2 or len(distinct) == len(cells):
            continue
        # Apply only where the dictionary actually shrinks the JSON.
        plain = sum(len(json.dumps(cell)) for cell in cells)
        lookup = {value: i for i, value in enumerate(distinct)}
        encoded = sum(
            4 if cell is None else len(str(lookup[cell])) for cell in cells
        ) + sum(len(json.dumps(value)) + 1 for value in distinct)
        if encoded >= plain:
            continue
        dictionaries[str(index)] = distinct
        for row in table_rows:
            if row[index] is not None:
                row[index] = lookup[row[index]]
    table = {"columns": columns, "rows": table_rows}
    if dictionaries:
        table["dict"] = dictionaries
    return table


def _encode_keyed(mapping: dict) -> dict:
    rows = []
    key_in_row = None
    for key, value in mapping.items():
        row = dict(value)
        if key_in_row is None:
            key_in_row = "slug" in row
        if "slug" not in row:
            row = {"slug": key, **row}
        rows.append(row)
    table = encode_table(rows)
    # Slug first for readability of the generated file.
    slug_index = table["columns"].index("slug")
    if slug_index:
        table["columns"].insert(0, table["columns"].pop(slug_index))
        for row in table["rows"]:
            row.insert(0, row.pop(slug_index))
        if "dict" in table:
            table["dict"] = {
                str(int(i) + 1) if int(i) < slug_index else i: values
                for i, values in table["dict"].items()
            }
    table["keyed_by"] = "slug"
    table["key_in_row"] = bool(key_in_row)
    return table


def _plain(value):
    """Round floats in a non-tabular payload member, shape intact.

    Only the TABLE_KEYS tables (and nested lists inside their
    rows) become tables; metadata like payroll_wages keeps its
    plain object shape for the dialog code that reads it.
    """
    if isinstance(value, list):
        return [_plain(item) for item in value]
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    return _round(value)


TABLE_KEYS = (
    "localities", "fiscal_years", "functions", "service_areas", "context",
    "authorities",
)


def encode_payload(payload: dict, format_note: str = FORMAT_NOTE) -> dict:
    """Encode a render_* payload's tabular members columnarly."""
    encoded = {}
    for key, value in payload.items():
        if key == "localities" and isinstance(value, dict):
            encoded[key] = _encode_keyed(value)
        elif key in TABLE_KEYS and isinstance(value, list):
            encoded[key] = encode_table(value)
        else:
            encoded[key] = _plain(value)
    encoded["format"] = format_note
    return encoded


def render_web_json(
    payload: dict, format_note: str = FORMAT_NOTE
) -> str:
    """Minified columnar JSON for a generated website dataset."""
    encoded = encode_payload(payload, format_note)
    return json.dumps(encoded, separators=(",", ":")) + "\n"


def _is_table(value) -> bool:
    return (
        isinstance(value, dict)
        and isinstance(value.get("columns"), list)
        and isinstance(value.get("rows"), list)
    )


def _decode_cell(value):
    if _is_table(value):
        return decode_table(value)
    if isinstance(value, list):
        return [_decode_cell(item) for item in value]
    if isinstance(value, dict):
        return {key: _decode_cell(item) for key, item in value.items()}
    return value


def decode_table(table: dict) -> list[dict]:
    """{columns, rows[, dict]} table -> list of row dicts."""
    columns = table["columns"]
    dictionaries = table.get("dict", {})
    rows = []
    for cells in table["rows"]:
        row: dict = {}
        for index, column in enumerate(columns):
            value = cells[index]
            if str(index) in dictionaries and value is not None:
                value = dictionaries[str(index)][value]
            value = _decode_cell(value)
            parts = column.split(".")
            target = row
            for part in parts[:-1]:
                target = target.setdefault(part, {})
            target[parts[-1]] = value
        rows.append(row)
    return rows


def decode_payload(payload: dict) -> dict:
    """Inverse of encode_payload (tests / verification)."""
    decoded = {}
    for key, value in payload.items():
        if key == "format":
            continue
        if key in TABLE_KEYS and _is_table(value):
            rows = decode_table(value)
            if value.get("keyed_by"):
                keyed = {}
                for row in rows:
                    slug = row["slug"]
                    if not value.get("key_in_row"):
                        row = {k: v for k, v in row.items() if k != "slug"}
                    keyed[slug] = row
                decoded[key] = keyed
            else:
                decoded[key] = rows
        else:
            decoded[key] = _decode_cell(value)
    return decoded
