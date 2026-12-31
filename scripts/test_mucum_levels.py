import json
import unittest
from pathlib import Path

from mucum_levels import reduce


def reply(*rows):
    return "<DataTable>" + "".join(
        f"<DadosHidrometereologicos><DataHora>{when} </DataHora><Nivel>{level}</Nivel></DadosHidrometereologicos>"
        for when, level in rows
    ) + "</DataTable>"


class MucumLevels(unittest.TestCase):
    def test_the_series_runs_from_the_lowest_reading_to_the_highest(self):
        # Newest first, as the service answers. The low water after the peak is another story.
        series = reduce(reply(
            ("2024-05-01 01:15:00", "100.00"),
            ("2024-05-01 01:00:00", "900.00"),
            ("2024-05-01 00:45:00", "1000.00"),
            ("2024-05-01 00:30:00", "640.00"),
            ("2024-05-01 00:15:00", "200.00"),
            ("2024-05-01 00:00:00", "260.00"),
        ))
        self.assertEqual(series, {"start": "2024-05-01T00:15", "minutes": 15, "cm": [200, 640, 1000]})

    def test_a_missing_reading_stays_missing(self):
        # 00:30 came without a level and 00:45 did not come at all.
        series = reduce(reply(
            ("2024-05-01 01:00:00", "1000.00"),
            ("2024-05-01 00:30:00", ""),
            ("2024-05-01 00:15:00", "300.00"),
            ("2024-05-01 00:00:00", "200.00"),
        ))
        self.assertEqual(series["cm"], [200, 300, None, None, 1000])

    def test_a_zero_is_a_reading(self):
        series = reduce(reply(("2024-05-01 00:15:00", "5.00"), ("2024-05-01 00:00:00", "0.00")))
        self.assertEqual(series["cm"], [0, 5])

    def test_an_answer_that_cannot_be_trusted_stops_the_script(self):
        twice = reply(("2024-05-01 00:15:00", "9"), ("2024-05-01 00:00:00", "3"), ("2024-05-01 00:00:00", "4"))
        between = reply(("2024-05-01 00:15:00", "9"), ("2024-05-01 00:07:00", "4"), ("2024-05-01 00:00:00", "3"))
        for text in (reply(), "<DataTable><Error>Sem dados</Error></DataTable>", twice, between):
            with self.assertRaises(ValueError):
                reduce(text)

    def test_the_bundled_series_keeps_readings_copied_by_hand_from_the_source(self):
        path = Path(__file__).parent / "search" / "mucum-levels.json"
        series = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual((series["start"], series["minutes"], len(series["cm"])), ("2024-04-28T19:30", 15, 337))
        # Hours after 28 April, 19:30, and the level ANA lists for that moment.
        for hours, cm in ((0, 234), (26, 507), (37.5, 918), (64.5, 1703), (65.25, 1845), (65.5, 1895), (84, 2557)):
            self.assertEqual(series["cm"][int(hours * 4)], cm)
        self.assertNotIn(None, series["cm"])


if __name__ == "__main__":
    unittest.main()
