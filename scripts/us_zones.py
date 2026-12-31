"""Rebuild src/uszones.json from the public forecast zones of the US National Weather Service.

Usage: python3 scripts/us_zones.py [path to a downloaded zip]

https://www.weather.gov/gis/PublicZones lists the current edition. NWS renames and splits
zones, so update EDITION when a new file takes effect.
"""

import io
import json
import sys
import zipfile
from pathlib import Path

from risk_areas import read, shapes, simplify

EDITION = "z_16ap26"
URL = f"https://www.weather.gov/source/gis/Shapefiles/WSOM/{EDITION}.zip"
TARGET = Path(__file__).resolve().parent.parent / "src" / "uszones.json"
STATES = set(
    "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT "
    "NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
)
# About 1.1 km of latitude, less for small pieces so narrow coasts keep their shape.
# Pieces under about 1 square km are dropped unless they are the largest of the zone.
TOLERANCE = 0.01
MIN_AREA = 0.0001


def area(ring):
    """Signed area in square degrees. Shapefiles store outer rings clockwise, so those are negative."""
    return sum(x * v - u * y for (x, y), (u, v) in zip(ring, ring[1:] + ring[:1])) / 2


def inside(point, ring):
    x, y = point
    hit = False
    for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]):
        if (b > y) != (d > y) and x < (c - a) * (y - b) / (d - b) + a:
            hit = not hit
    return hit


def encode(ring):
    """Latitude and longitude with three decimals, in the format decodeLine reads in app.js."""
    text, last, steps = "", (0, 0), 0
    for x, y in simplify(ring, min(TOLERANCE, 0.03 * abs(area(ring)) ** 0.5)):
        point = (round(y * 1000), round(x * 1000))
        if steps and point == last:
            continue
        for now, before in zip(point, last):
            n = (now - before) << 1
            n = ~n if n < 0 else n
            while n >= 32:
                text += chr(95 + (n & 31))
                n >>= 5
            text += chr(n + 63)
        last, steps = point, steps + 1
    return text if steps > 3 else ""


def polygons(rings):
    """Group rings as [outer, hole, ...] so an enclave is not read as part of the zone around it."""
    sized = [(area(ring), ring) for ring in rings]
    outer = sorted((r for r in sized if r[0] < 0), key=lambda r: r[0])
    kept = [r for r in outer if -r[0] >= MIN_AREA] or outer[:1]
    result = [[ring, encode(ring)] for _, ring in kept]
    for size, ring in sized:
        if size < MIN_AREA:
            continue
        home = next((p for p in reversed(result) if inside(ring[0], p[0])), None)
        line = encode(ring)
        if home and line:
            home.append(line)
    return [p[1:] for p in result if p[1]]


def build(records):
    rings = {}
    for row, parts in records:
        # A zone that spans two time zones or offices has more than one record.
        if row["STATE"] in STATES:
            rings.setdefault(f"{row['STATE']}Z{row['ZONE']}", []).extend(parts)
    zones = {code: polygons(rings[code]) for code in sorted(rings)}
    empty = [code for code, shape in zones.items() if not shape]
    missing = STATES - {code[:2] for code in zones}
    if empty or missing or len(zones) < 3800:
        raise ValueError(f"{len(zones)} zones, no outline for {empty}, no zone in {sorted(missing)}")
    return zones


def main():
    raw = Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else read(URL)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        if f"{EDITION}.shp" not in archive.namelist():
            raise ValueError(f"The archive is not {EDITION}")
        zones = build(shapes(archive))
    body = json.dumps({"edition": EDITION, "zones": zones}, separators=(",", ":"))
    TARGET.write_text(body + "\n", encoding="utf-8")
    print(len(zones), "zones,", len(body) // 1024, "KB")


if __name__ == "__main__":
    main()
