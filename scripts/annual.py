"""Final EIA-923 annual totals, kept apart from the monthly readings."""
import io
import re
import zipfile

import openpyxl
from wind import plant_key

PRIME, FUEL, TOTAL, YEAR = 13, 14, 95, 96


def final_year(archive):
    """Year of a final release, or None while EIA still calls it preliminary."""
    with zipfile.ZipFile(archive) as data:
        for name in data.namelist():
            found = re.search(r"Schedules_2_3_4_5_M_12_(\d{4})_Final\.xlsx$", name)
            if found:
                return found[1]
    return None


def annual_totals(rows, units, year):
    """Add the annual net generation column, in MWh, once per eligible row.

    A row counts only when the plant's current inventory has its prime mover.
    A blank is unknown, not zero. Zero and negative totals are kept.
    """
    totals = {}
    for r in rows:
        if r[0] is None:
            continue
        key = plant_key(r[0], r[PRIME])
        if key not in units or not isinstance(r[TOTAL], (int, float)):
            continue
        if r[FUEL] != "WND" if key.startswith("w") else r[PRIME] not in units[key]:
            continue
        if str(r[YEAR]) != year:
            raise ValueError("EIA-923 row from another year")
        totals[key] = totals.get(key, 0) + r[TOTAL]
    return {key: round(value, 2) for key, value in totals.items()}


def read_annual(archive, units):
    year = final_year(archive)
    if not year:
        return None
    with zipfile.ZipFile(archive) as data:
        name = next(n for n in data.namelist() if f"Schedules_2_3_4_5_M_12_{year}_Final" in n)
        sheet = openpyxl.load_workbook(io.BytesIO(data.read(name)), read_only=True,
                                       data_only=True).worksheets[0]
        rows = sheet.iter_rows(min_row=6, values_only=True)
        header = next(rows)
        if not str(header[TOTAL]).startswith("Net Generation") or header[YEAR] != "YEAR":
            raise ValueError("EIA-923 annual columns moved")
        return dict(year=year, totals=annual_totals(rows, units, year))


def keep_valid(new, old, least=3000):
    """Accept revisions of the same year. Refuse an older or truncated release."""
    if not new or len(new["totals"]) < least:
        raise ValueError("Incomplete EIA-923 annual totals")
    if old and (new["year"] < old["year"] or len(new["totals"]) < .9 * len(old["totals"])):
        raise ValueError("Refusing older or truncated EIA-923 annual totals")
    return new
