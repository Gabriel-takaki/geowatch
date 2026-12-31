import gzip
import os
import tempfile
import unittest

import river_rise as rule
import river_rise_ana as ana

HOUR = 3600
GAUGE = {"code": "1", "name": "Made up", "region": "South", "kind": {250.0: "attention"}, "th": [250.0]}


def reply(levels):
    """A telemetry reply, newest first like the service, one reading every 15 minutes from 1 January 2023."""
    rows = []
    for n, level in enumerate(levels):
        day, minutes = divmod(15 * n, 1440)
        stamp = f"2023-01-{day + 1:02d} {minutes // 60:02d}:{minutes % 60:02d}:00 "
        shown = "<Nivel />" if level is None else f"<Nivel>{level:.2f}</Nivel>"
        rows.append(
            f"<DadosHidrometereologicos><CodEstacao>1</CodEstacao><DataHora>{stamp}</DataHora>"
            f"<Vazao />{shown}<Chuva>0.00</Chuva></DadosHidrometereologicos>"
        )
    return "<DataTable>" + "\n".join(reversed(rows)) + "</DataTable>"


def station(levels):
    with tempfile.TemporaryDirectory() as folder:
        with gzip.open(os.path.join(folder, "1-2023.xml.gz"), "wt", encoding="utf-8") as f:
            f.write(reply(levels))
        return ana.series(folder, GAUGE, ["2023"])


class Reading(unittest.TestCase):
    def test_stamps_are_brasilia_time_and_blank_levels_are_left_out(self):
        found = station([100, None, -3])
        self.assertEqual(found["t"], [1672542000, 1672542000 + 1800])
        self.assertEqual(found["v"], [100, -3])


class KnownCase(unittest.TestCase):
    def test_a_steady_rise_gives_the_displays_and_the_lead_worked_out_by_hand(self):
        # Flat at 100 cm for 12 h, then 12 cm/h: the level meets 250 cm 12.5 h after the rise starts.
        # The line says 5.5 h at hour 7 and 1.5 h at hour 11. A reader sees each reading an hour later,
        # so the first of the five displays is seen at hour 8, which is 4.5 h ahead.
        levels = [100] * 48 + [100 + 3 * n for n in range(61)] + [280] * 240
        river = station(levels)
        crossings = rule.find_crossings([river])[0]
        displays, episodes, warned = rule.score([river], crossings, 6, 6)
        start = river["t"][48]
        self.assertEqual([(o[3] - start) / HOUR for o in displays], [7, 8, 9, 10, 11])
        self.assertEqual([o[1] / HOUR for o in displays], [5.5, 4.5, 3.5, 2.5, 1.5])
        self.assertEqual([e[4:] for e in episodes], [(True, False)])
        self.assertEqual([lead for *_, lead in warned], [4.5])

    def test_a_rise_that_stops_short_is_an_episode_that_is_not_confirmed(self):
        levels = [100] * 48 + [100 + 3 * n for n in range(41)] + [220] * 240
        river = station(levels)
        _, episodes, warned = rule.score([river], rule.find_crossings([river])[0], 6, 6)
        self.assertEqual([e[4:] for e in episodes], [(False, False)])
        self.assertEqual(warned, [])


def event(region, first, last=None, hit=True):
    return {"region": region, "start": first * HOUR, "end": (first if last is None else last) * HOUR,
            "what": "episode", "hit": hit}


class Storms(unittest.TestCase):
    def test_events_less_than_two_days_apart_in_a_region_share_a_storm(self):
        events = [event("South", 0, 30), event("South", 70), event("South", 119), event("Southeast", 10)]
        ana.mark_storms(events)
        south, chained, later, southeast = (e["storm"] for e in events)
        self.assertEqual(south, chained)
        self.assertNotEqual(chained, later)
        self.assertNotIn(southeast, (south, later))

    def test_one_storm_cannot_give_a_narrow_interval(self):
        events = [event("South", n, hit=n % 2 == 0) for n in range(40)]
        ana.mark_storms(events)
        self.assertIsNone(ana.interval(events, "episode"))

    def test_the_interval_follows_storms_and_not_events(self):
        # Ten storms, each all right or all wrong. Ten events a storm must not narrow the interval.
        few = [event("South", 100 * s, hit=s % 2 == 0) for s in range(10)]
        many = [event("South", 100 * s + n, hit=s % 2 == 0) for s in range(10) for n in range(10)]
        for events in (few, many):
            ana.mark_storms(events)
        self.assertEqual(ana.interval(few, "episode"), ana.interval(many, "episode"))


if __name__ == "__main__":
    unittest.main()
