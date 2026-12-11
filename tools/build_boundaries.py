#!/usr/bin/env python3
"""Build data/virginia-localities.geojson from Census boundary data.

Source: U.S. Census Bureau, Cartographic Boundary Files 2025,
cb_2025_us_county_500k (1:500,000, shoreline-clipped), downloaded from
https://www2.census.gov/geo/tiger/GENZ2025/shp/cb_2025_us_county_500k.zip

The cartographic boundary files are used instead of raw TIGER/Line
shapefiles because they are pre-clipped to the shoreline: raw county
polygons extend into Chesapeake Bay and the Atlantic, which would fill
in the Bay and visually fuse the Eastern Shore to the mainland.

Census TIGER/Line products are not copyrighted and are free to use in a
product or publication with acknowledgment to the U.S. Census Bureau as
the source. Boundaries are for statistical purposes and are not legal
land descriptions.

Standard library only: this script parses the .shp/.dbf pair itself so
the repo needs no GIS dependencies. Virginia rows are STATEFP=51;
LSAD 06 = county, LSAD 25 = independent city. Bedford City is absent
(it reverted to a town in Bedford County in 2013), giving the current
95 counties + 38 independent cities = 133 localities.

Usage:
    python3 tools/build_boundaries.py [--zip PATH] [--tolerance DEG]

Without --zip the Census file is downloaded to a temp directory.
"""

from __future__ import annotations

import argparse
import io
import json
import struct
import sys
import urllib.request
import zipfile
from pathlib import Path

SOURCE_URL = (
    "https://www2.census.gov/geo/tiger/GENZ2025/shp/cb_2025_us_county_500k.zip"
)
REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUT = REPO_ROOT / "data" / "virginia-localities.geojson"
# ~150 m at Virginia latitudes; the 1:500k source is already generalized,
# this mainly trims vertex count for the web.
DEFAULT_TOLERANCE = 0.0015
# 4 decimals is ~11 m -- under a third of a pixel even at maximum
# zoom (40x), and ~17 KB smaller gzipped than 5 decimals.
COORD_DECIMALS = 4


def read_dbf(data: bytes) -> list[dict[str, str]]:
    """Parse a dBASE III table into a list of string dicts."""
    record_count, header_len, record_len = struct.unpack("<IHH", data[4:12])
    fields: list[tuple[str, int]] = []
    offset = 32
    while data[offset] != 0x0D:
        name = data[offset : offset + 11].split(b"\0")[0].decode("ascii")
        fields.append((name, data[offset + 16]))
        offset += 32
    rows = []
    for i in range(record_count):
        record = data[header_len + i * record_len : header_len + (i + 1) * record_len]
        pos = 1  # deletion flag
        row = {}
        for name, length in fields:
            row[name] = record[pos : pos + length].decode("utf-8", "replace").strip()
            pos += length
        rows.append(row)
    return rows


def read_shp_polygons(data: bytes) -> list[list[list[tuple[float, float]]]]:
    """Parse polygon records; returns one list of rings per record.

    Records are returned in file order, which matches .dbf row order.
    """
    if struct.unpack(">i", data[0:4])[0] != 9994:
        raise ValueError("not a shapefile (bad file code)")
    records: list[list[list[tuple[float, float]]]] = []
    pos = 100  # file header
    while pos < len(data):
        _record_no, content_words = struct.unpack(">2i", data[pos : pos + 8])
        content = data[pos + 8 : pos + 8 + content_words * 2]
        shape_type = struct.unpack("<i", content[0:4])[0]
        if shape_type == 0:  # null shape
            records.append([])
        elif shape_type == 5:  # polygon
            num_parts, num_points = struct.unpack("<2i", content[36:44])
            starts = list(struct.unpack(f"<{num_parts}i", content[44 : 44 + 4 * num_parts]))
            points_offset = 44 + 4 * num_parts
            points = [
                struct.unpack(
                    "<2d", content[points_offset + 16 * i : points_offset + 16 * (i + 1)]
                )
                for i in range(num_points)
            ]
            rings = []
            for j, start in enumerate(starts):
                end = starts[j + 1] if j + 1 < num_parts else num_points
                rings.append(points[start:end])
            records.append(rings)
        else:
            raise ValueError(f"unsupported shape type {shape_type}")
        pos += 8 + content_words * 2
    return records


def signed_area(ring: list[tuple[float, float]]) -> float:
    total = 0.0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:], strict=False):
        total += x1 * y2 - x2 * y1
    return total / 2.0


def point_in_ring(point: tuple[float, float], ring: list[tuple[float, float]]) -> bool:
    x, y = point
    inside = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:], strict=False):
        if (y1 > y) != (y2 > y):
            x_cross = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < x_cross:
                inside = not inside
    return inside


def rings_to_polygons(
    rings: list[list[tuple[float, float]]],
) -> list[list[list[tuple[float, float]]]]:
    """Group shapefile rings into GeoJSON polygons (outer ring + holes).

    In shapefiles outer rings wind clockwise (negative signed area in
    lon/lat coordinates) and holes counter-clockwise.
    """
    outers = [r for r in rings if signed_area(r) < 0]
    holes = [r for r in rings if signed_area(r) >= 0]
    if not outers and rings:  # defensive: treat the largest ring as outer
        outers = [max(rings, key=lambda r: abs(signed_area(r)))]
        holes = [r for r in rings if r is not outers[0]]
    polygons: list[list[list[tuple[float, float]]]] = [[outer] for outer in outers]
    for hole in holes:
        for polygon in polygons:
            if point_in_ring(hole[0], polygon[0]):
                polygon.append(hole)
                break
        else:
            polygons.append([hole])
    return polygons


def simplify_ring(
    ring: list[tuple[float, float]], tolerance: float
) -> list[tuple[float, float]]:
    """Douglas-Peucker simplification of a closed ring."""
    if len(ring) <= 4 or tolerance <= 0:
        return ring
    points = ring[:-1] if ring[0] == ring[-1] else list(ring)
    if len(points) <= 3:
        return ring
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        first, last = stack.pop()
        if last - first < 2:
            continue
        x1, y1 = points[first]
        x2, y2 = points[last]
        dx, dy = x2 - x1, y2 - y1
        length_sq = dx * dx + dy * dy
        worst_index, worst_distance = -1, tolerance
        for i in range(first + 1, last):
            x, y = points[i]
            if length_sq == 0:
                distance = ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
            else:
                distance = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / length_sq**0.5
            if distance > worst_distance:
                worst_index, worst_distance = i, distance
        if worst_index >= 0:
            keep[worst_index] = True
            stack.append((first, worst_index))
            stack.append((worst_index, last))
    simplified = [p for p, kept in zip(points, keep, strict=True) if kept]
    if len(simplified) < 3:
        return ring
    simplified.append(simplified[0])
    return simplified


def rounded_ring(ring: list[tuple[float, float]]) -> list[list[float]]:
    out: list[list[float]] = []
    for x, y in ring:
        point = [round(x, COORD_DECIMALS), round(y, COORD_DECIMALS)]
        if not out or out[-1] != point:
            out.append(point)
    if out and out[0] != out[-1]:
        out.append(list(out[0]))
    return out


def build_features(
    rows: list[dict[str, str]],
    shapes: list[list[list[tuple[float, float]]]],
    tolerance: float,
) -> list[dict]:
    features = []
    for row, rings in zip(rows, shapes, strict=True):
        if row["STATEFP"] != "51":
            continue
        polygons = []
        for polygon in rings_to_polygons(rings):
            cleaned = []
            for ring in polygon:
                simplified = rounded_ring(simplify_ring(ring, tolerance))
                if len(simplified) >= 4:
                    cleaned.append(simplified)
            if cleaned:
                polygons.append(cleaned)
        if len(polygons) == 1:
            geometry = {"type": "Polygon", "coordinates": polygons[0]}
        else:
            geometry = {"type": "MultiPolygon", "coordinates": polygons}
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "geoid": row["GEOID"],
                    "name": row["NAME"],
                    "namelsad": row["NAMELSAD"],
                    "lsad": row["LSAD"],
                },
                "geometry": geometry,
            }
        )
    features.sort(key=lambda f: f["properties"]["geoid"])
    return features


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--zip", type=Path, help="local Census zip (skip download)")
    parser.add_argument("--tolerance", type=float, default=DEFAULT_TOLERANCE)
    parser.add_argument("--out", type=Path, default=OUTPUT)
    args = parser.parse_args(argv)

    if args.zip:
        archive = zipfile.ZipFile(args.zip)
    else:
        print(f"Downloading {SOURCE_URL}")
        with urllib.request.urlopen(  # noqa: S310 - fixed Census URL
            SOURCE_URL, timeout=60
        ) as response:
            payload = response.read(100_000_001)
        if len(payload) > 100_000_000:
            print("Census download exceeds size cap", file=sys.stderr)
            return 1
        archive = zipfile.ZipFile(io.BytesIO(payload))

    names = archive.namelist()
    for info in archive.infolist():
        if info.file_size > 100_000_000:
            print(f"zip member too large: {info.filename}", file=sys.stderr)
            return 1
    shp_name = next(n for n in names if n.endswith(".shp"))
    dbf_name = next(n for n in names if n.endswith(".dbf"))
    rows = read_dbf(archive.read(dbf_name))
    shapes = read_shp_polygons(archive.read(shp_name))
    if len(rows) != len(shapes):
        print(f"row/shape mismatch: {len(rows)} vs {len(shapes)}", file=sys.stderr)
        return 1

    features = build_features(rows, shapes, args.tolerance)
    counties = sum(1 for f in features if f["properties"]["lsad"] == "06")
    cities = sum(1 for f in features if f["properties"]["lsad"] == "25")
    if (len(features), counties, cities) != (133, 95, 38):
        print(
            f"expected 133 localities (95 counties, 38 cities), "
            f"got {len(features)} ({counties}, {cities})",
            file=sys.stderr,
        )
        return 1
    collection = {
        "type": "FeatureCollection",
        "name": "virginia-localities",
        "source": (
            "U.S. Census Bureau, Cartographic Boundary Files 2025, "
            "cb_2025_us_county_500k (1:500,000), Virginia county-equivalents, "
            "simplified for web display. Boundaries are for statistical "
            "purposes and are not legal land descriptions."
        ),
        "source_url": SOURCE_URL,
        "features": features,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(collection, separators=(",", ":")) + "\n", encoding="utf-8")
    print(
        f"Wrote {args.out}: {len(features)} localities "
        f"({counties} counties, {cities} independent cities), "
        f"{args.out.stat().st_size:,} bytes"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
