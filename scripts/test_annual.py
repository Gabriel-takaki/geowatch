import tempfile
import unittest
import zipfile
from pathlib import Path

import openpyxl
from annual import annual_totals, final_year, keep_valid, read_annual


def row(plant, prime, total, fuel="NG", year=2025, months=None):
    r = [None] * 97
    r[0], r[13], r[14], r[95], r[96] = plant, prime, fuel, total, year
    r[79:91] = months or [None] * 12
    return r


UNITS = {"1": {"ST"}, "2": {"CA", "CT"}, "3": {"IC"}, "w3": {"WT"}, "4": {"GT"}}


class Annual(unittest.TestCase):
    def totals(self, *rows):
        return annual_totals(rows, UNITS, "2025")

    def test_reads_the_annual_column_once_per_row(self):
        # The months are present too and must not be added on top.
        self.assertEqual(self.totals(row(1, "ST", 120, months=[10] * 12)), {"1": 120})
        # Fuels and prime movers of one plant are separate rows of one total.
        self.assertEqual(self.totals(row(2, "CA", 5.5), row(2, "CT", 10), row(2, "CT", 1, "DFO")), {"2": 16.5})

    def test_zero_and_negative_are_readings_and_blank_is_not(self):
        self.assertEqual(self.totals(row(1, "ST", 0), row(3, "IC", -157), row(4, "GT", None), row(2, "CA", ".")),
                         {"1": 0, "3": -157})

    def test_mixed_site_keeps_wind_thermal_and_solar_apart(self):
        self.assertEqual(self.totals(row(3, "IC", 7, "DFO"), row(3, "WT", 90, "WND"), row(3, "PV", 40, "SUN")),
                         {"3": 7, "w3": 90})

    def test_unmapped_plants_and_prime_movers_are_left_out(self):
        self.assertEqual(self.totals(row(1, "GT", 9), row(99999, "ST", 9), row(None, None, 9)), {})

    def test_rows_of_another_year_are_rejected(self):
        with self.assertRaises(ValueError):
            self.totals(row(1, "ST", 1, year=2024))

    def archive(self, folder, stamp, header="Net Generation\n(Megawatthours)"):
        book = openpyxl.Workbook()
        for _ in range(5):
            book.active.append(["title"])
        top = [None] * 97
        top[95], top[96] = header, "YEAR"
        book.active.append(top)
        book.active.append(row(1, "ST", 12))
        book.save(folder / "book.xlsx")
        with zipfile.ZipFile(folder / "f923.zip", "w") as data:
            data.write(folder / "book.xlsx", f"EIA923_Schedules_2_3_4_5_{stamp}.xlsx")
        return folder / "f923.zip"

    def test_only_final_releases_count(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            for stamp in ("M_12_2025_20FEB2026", "M_10_2025_18DEC2025"):
                path = self.archive(folder, stamp)
                self.assertIsNone(final_year(path))
                self.assertIsNone(read_annual(path, UNITS))
            path = self.archive(folder, "M_12_2025_Final")
            self.assertEqual(read_annual(path, UNITS), {"year": "2025", "totals": {"1": 12}})
            with self.assertRaises(ValueError):
                read_annual(self.archive(folder, "M_12_2025_Final", "Netgen\nDecember"), UNITS)

    def test_revisions_replace_and_bad_releases_do_not(self):
        make = lambda year, count, value=1: dict(year=year, totals={str(i): value for i in range(count)})
        old = make("2025", 100)
        self.assertEqual(keep_valid(make("2025", 99, 2), old, 50)["totals"]["0"], 2)
        self.assertEqual(keep_valid(make("2026", 100), old, 50)["year"], "2026")
        for bad in (None, make("2025", 40), make("2025", 80), make("2024", 100)):
            with self.assertRaises(ValueError):
                keep_valid(bad, old, 50)


if __name__ == "__main__":
    unittest.main()
