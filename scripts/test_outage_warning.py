"""Unit tests for scripts/outage_warning.py."""
from datetime import timedelta
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import outage_warning as ow


class OutageWarningTests(unittest.TestCase):
    def test_top_share_level_matches_validated_rank_selector(self):
        # 347 days (2024-01-20..2024-12-31): round(10/366 * 347) - 1 = 8 (9th largest)
        values = [float(i) for i in range(1, 348)]
        self.assertEqual(ow.top_share_level(values, ow.ALERT_TOP_SHARE), 339.0)
        with self.assertRaises(ValueError):
            ow.top_share_level([], 0.05)

    def test_build_table_filters_regions_completeness_comparability_and_duplicates(self):
        days = [
            (ow.START_DAY + timedelta(i)).isoformat()
            for i in range((ow.END_DAY - ow.START_DAY).days + 1)
        ]
        cities_info = {
            "3547809": {"name": "Santo André/SP", "customers": 52000.0},
            "2304400": {"name": "Fortaleza/CE", "customers": 900000.0},
            "3151800": {"name": "Poços de Caldas/MG", "customers": 70000.0},
            "3304557": {"name": "Rio de Janeiro/RJ", "customers": 2000000.0},
        }
        geowatch_cities = {cid: ["City", -23.0, -46.0, 0] for cid in cities_info}

        daily = []
        forecasts = []
        for idx, d in enumerate(days):
            yr = int(d[:4])
            daily.append({"city": "3547809", "day": d, "interruptions": "10", "customers": "52000"})
            # Duplicate daily row for an incomplete city must not inflate seen-day fraction
            if yr != 2026 or idx % 5 == 0:
                daily.append({"city": "3151800", "day": d, "interruptions": "10", "customers": "70000"})
                daily.append({"city": "3151800", "day": d, "interruptions": "0", "customers": "70000"})
                daily.append({"city": "3151800", "day": d, "interruptions": "0", "customers": "70000"})
            # Northeast city excluded by IBGE state prefix gate
            daily.append({"city": "2304400", "day": d, "interruptions": "10", "customers": "900000"})
            # Customer base jump > 1.3x in 2026 excluded by comparability gate
            daily.append({
                "city": "3304557",
                "day": d,
                "interruptions": "10",
                "customers": "3000000" if yr == 2026 else "2000000",
            })
            if d < ow.LEARN_CUTOFF:
                # 9 high days -> 9th largest (index 8) is 55.0 / 58.0
                g1 = 55.0 if idx < 9 else 30.0
                g2 = 58.0 if idx < 9 else 31.0
                for cid in cities_info:
                    forecasts.append({"city": cid, "day": d, "gust1": str(g1), "gust2": str(g2)})

        result = ow.build_table(cities_info, daily, forecasts, geowatch_cities)
        self.assertEqual(result["year"], 2024)
        self.assertEqual(list(result["cities"].keys()), ["3547809"])
        self.assertEqual(result["cities"]["3547809"], [55.0, 58.0])

    def test_build_table_rejects_sparse_2024_forecasts(self):
        days = [
            (ow.START_DAY + timedelta(i)).isoformat()
            for i in range((ow.END_DAY - ow.START_DAY).days + 1)
        ]
        cities_info = {"3547809": {"name": "Santo André/SP", "customers": 52000.0}}
        geowatch_cities = {"3547809": ["Santo André", -23.67, -46.54, 0]}
        daily = [
            {"city": "3547809", "day": d, "interruptions": "10", "customers": "52000"}
            for d in days
        ]
        sparse_forecasts = [
            {"city": "3547809", "day": d, "gust1": "40.0", "gust2": "40.0"}
            for d in days[:50]
        ]
        with self.assertRaises(ValueError):
            ow.build_table(cities_info, daily, sparse_forecasts, geowatch_cities)

    def test_bundled_table_matches_cities_and_region_gate(self):
        table = json.loads(ow.OUT_PATH.read_text(encoding="utf-8"))
        cities = json.loads(ow.CITIES_PATH.read_text(encoding="utf-8"))
        self.assertEqual(table["year"], 2024)
        self.assertEqual(len(table["cities"]), 34)
        self.assertIn("3547809", table["cities"])
        self.assertIn("3550308", table["cities"])
        for cid, pair in table["cities"].items():
            self.assertIn(cid, cities)
            self.assertIn(cid[:2], ow.SOUTH_SOUTHEAST_PREFIXES)
            self.assertEqual(len(pair), 2)
            self.assertTrue(all(25.0 <= v <= 85.0 for v in pair))


if __name__ == "__main__":
    unittest.main()
