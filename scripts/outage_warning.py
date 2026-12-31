"""Build src/outage-warning-br.json from archived 2024 GFS forecasts and ANEEL records.

Reproduces the exact 2024 top-10-day wind-gust alert thresholds per city from
issue #66 (Eduardo-Ferraz's 52-city replication plus Santo Andre) for South and
Southeast Brazilian municipalities passing the 2024-2026 ANEEL completeness and
year-to-year comparability filters.

Usage:
    python3 scripts/outage_warning.py [evidence_dir]

If evidence_dir is given, reads cities.json, daily.csv, and forecasts.csv from
that local folder; otherwise reads the pinned snapshot from issue #66.
"""
from __future__ import annotations

import csv
from datetime import date, timedelta
import json
from pathlib import Path
import sys
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
CITIES_PATH = ROOT / "src" / "cities.json"
OUT_PATH = ROOT / "src" / "outage-warning-br.json"

EVIDENCE_BASE = (
    "https://raw.githubusercontent.com/Eduardo-Ferraz/geowatch/"
    "48fe6382c5a2cd8d42bcdd6d6e309296d57d97ba/outage-warning"
)
SOUTH_SOUTHEAST_PREFIXES = {"31", "32", "33", "35", "41", "42", "43"}
START_DAY = date(2024, 1, 20)
END_DAY = date(2026, 10, 31)
LEARN_CUTOFF = "2025-01-01"
ALERT_TOP_SHARE = 10.0 / 366.0
MIN_LEARN_DAYS = 300


def top_share_level(values: list[float], share: float) -> float:
    """Match test.py: sorted(values, reverse=True)[round(share * len(values)) - 1]."""
    if not values:
        raise ValueError("Cannot select threshold from an empty sequence")
    ordered = sorted(values, reverse=True)
    idx = max(0, min(len(ordered) - 1, round(share * len(ordered)) - 1))
    return ordered[idx]


def build_table(
    cities_info: dict,
    daily_rows: list[dict],
    forecast_rows: list[dict],
    geowatch_cities: dict,
) -> dict:
    days = [
        (START_DAY + timedelta(i)).isoformat()
        for i in range((END_DAY - START_DAY).days + 1)
    ]
    day_set = set(days)
    year_len = {
        y: sum(1 for d in days if d.startswith(f"{y}-"))
        for y in (2024, 2025, 2026)
    }

    city_ids = list(cities_info.keys())
    seen = {cid: {2024: set(), 2025: set(), 2026: set()} for cid in city_ids}
    count = {cid: {2024: 0, 2025: 0, 2026: 0} for cid in city_ids}
    customers = {cid: {2024: 0.0, 2025: 0.0, 2026: 0.0} for cid in city_ids}

    for row in daily_rows:
        day = row["day"]
        cid = row["city"]
        if day not in day_set or cid not in seen:
            continue
        yr = int(day[:4])
        seen[cid][yr].add(day)
        count[cid][yr] += int(row["interruptions"])
        customers[cid][yr] = float(row["customers"])

    gust24 = {cid: [] for cid in city_ids}
    gust48 = {cid: [] for cid in city_ids}
    for row in forecast_rows:
        day = row["day"]
        cid = row["city"]
        if day not in day_set or day >= LEARN_CUTOFF or cid not in gust24:
            continue
        if row.get("gust1"):
            gust24[cid].append(float(row["gust1"]))
        if row.get("gust2"):
            gust48[cid].append(float(row["gust2"]))

    selected = {}
    for cid in sorted(city_ids):
        if len(cid) != 7 or not cid.isdigit():
            continue
        if cid[:2] not in SOUTH_SOUTHEAST_PREFIXES:
            continue
        if min(len(seen[cid][y]) / year_len[y] for y in (2024, 2025, 2026)) < 0.5:
            continue
        rates = [count[cid][y] / year_len[y] for y in (2024, 2025, 2026)]
        cust_vals = [customers[cid][y] for y in (2024, 2025, 2026)]
        if min(rates) <= 0 or max(rates) > 5.0 * min(rates):
            continue
        if min(cust_vals) <= 0 or max(cust_vals) > 1.3 * min(cust_vals):
            continue
        if cid not in geowatch_cities:
            name = cities_info[cid].get("name", cid)
            raise ValueError(f"City {cid} ({name}) missing from src/cities.json")
        if len(gust24[cid]) < MIN_LEARN_DAYS or len(gust48[cid]) < MIN_LEARN_DAYS:
            raise ValueError(
                f"Incomplete 2024 forecasts for {cid}: "
                f"{len(gust24[cid])}/{len(gust48[cid])} days"
            )
        t24 = round(top_share_level(gust24[cid], ALERT_TOP_SHARE), 1)
        t48 = round(top_share_level(gust48[cid], ALERT_TOP_SHARE), 1)
        if not (25.0 <= t24 <= 85.0 and 25.0 <= t48 <= 85.0):
            raise ValueError(f"Out-of-range gust thresholds for {cid}: {t24}, {t48}")
        selected[cid] = [t24, t48]

    return {
        "year": 2024,
        "basis": "NOAA GFS (gfs_seamless) daily peak 10 m wind gust, 2024 top-10-day rank per city",
        "cities": selected,
    }


def fetch_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "geowatch-outage-warning"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def load_source(name: str, local_dir: Path | None) -> str:
    if local_dir is not None:
        return (local_dir / name).read_text(encoding="utf-8")
    return fetch_text(f"{EVIDENCE_BASE}/{name}")


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    local_dir = Path(args[0]) if args else None
    geowatch_cities = json.loads(CITIES_PATH.read_text(encoding="utf-8"))
    cities_info = json.loads(load_source("cities.json", local_dir))
    daily_rows = list(csv.DictReader(load_source("daily.csv", local_dir).splitlines()))
    forecast_rows = list(
        csv.DictReader(load_source("forecasts.csv", local_dir).splitlines())
    )
    table = build_table(cities_info, daily_rows, forecast_rows, geowatch_cities)
    OUT_PATH.write_text(
        json.dumps(table, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(table['cities'])} cities to {OUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
