import unittest

from datetime import datetime

from rain_warnings import between, classify, clean, join, ordinary_days, rain_gap, rain_test, readers_differ, stop, tell


def reading(start, end, level=2):
    return {"start": start, "end": end, "level": level}


class JoinTwoReadings(unittest.TestCase):
    def test_overlap_takes_the_widest_range(self):
        got = join(reading("2024-01-10 18:00", "2024-01-10 20:00"), reading("2024-01-10 19:00", "2024-01-10 23:00"))
        self.assertEqual(got["range"], ("2024-01-10 18:00", "2024-01-10 23:00"))
        self.assertEqual(got["how"], "both")

    def test_one_hour_apart_still_joins_and_more_does_not(self):
        near = join(reading("2024-01-10 18:00", "2024-01-10 19:00"), reading("2024-01-10 20:00", "2024-01-10 21:00"))
        self.assertEqual(near["range"], ("2024-01-10 18:00", "2024-01-10 21:00"))
        far = join(reading("2024-01-10 18:00", "2024-01-10 19:00"), reading("2024-01-10 20:01", "2024-01-10 21:00"))
        self.assertIsNone(far["range"])
        self.assertEqual(far["how"], "readers differ")

    def test_apart_the_better_source_wins(self):
        got = join(reading("2024-01-10 01:00", "2024-01-10 02:00", 3), reading("2024-01-10 08:00", "2024-01-10 09:00", 1))
        self.assertEqual(got["range"], ("2024-01-10 08:00", "2024-01-10 09:00"))
        self.assertEqual(got["how"], "readers differ")

    def test_twelve_hours_is_the_limit_for_every_row(self):
        whole = join(reading("2024-01-10 00:00", "2024-01-10 06:00"), reading("2024-01-10 05:00", "2024-01-10 12:00"))
        self.assertEqual(whole["range"], ("2024-01-10 00:00", "2024-01-10 12:00"))
        wide = join(reading("2024-01-10 00:00", "2024-01-10 06:00"), reading("2024-01-10 05:00", "2024-01-10 12:01"))
        self.assertIsNone(wide["range"])
        self.assertEqual(wide["how"], "too wide")

    def test_only_the_day_is_not_an_hour(self):
        day = reading("2024-01-10 00:00", "2024-01-11 00:00")
        self.assertEqual(join(day, day)["how"], "no hour")
        no_start = reading("", "2024-01-10 09:00")
        self.assertEqual(join(no_start, no_start)["how"], "no hour")

    def test_one_reader_alone_needs_the_check_of_the_source(self):
        one, none = reading("2024-01-10 18:00", "2024-01-10 20:00"), reading("", "")
        self.assertIsNone(join(one, none)["range"])
        self.assertEqual(join(one, none)["how"], "one reader")
        self.assertIsNone(join(one, none, accepted=False)["range"])
        for pair in ((one, none), (none, one)):
            self.assertEqual(join(*pair, accepted=True)["range"], ("2024-01-10 18:00", "2024-01-10 20:00"))

    def test_the_reading_fails_only_above_one_third(self):
        same = (reading("2024-01-10 18:00", "2024-01-10 20:00"),) * 2
        apart = (reading("2024-01-10 01:00", "2024-01-10 02:00"), reading("2024-01-10 08:00", "2024-01-10 09:00"))
        alone = (reading("2024-01-10 18:00", "2024-01-10 20:00"), reading("", ""))
        self.assertEqual(readers_differ([same, same, apart, alone]), (1, 3, False))
        self.assertEqual(readers_differ([same, apart, alone]), (1, 2, True))


class RainAgainstDocumentedHour(unittest.TestCase):
    def test_gap_is_zero_when_ranges_touch_and_counts_from_the_nearest_ends(self):
        hour = ("2024-01-10 18:00", "2024-01-10 20:00")
        self.assertEqual(rain_gap(hour, ("2024-01-10 12:00", "2024-01-10 18:00")), 0)
        self.assertEqual(rain_gap(hour, ("2024-01-10 08:00", "2024-01-10 11:30")), 6.5)
        self.assertEqual(rain_gap(hour, ("2024-01-11 02:00", "2024-01-11 05:00")), 6)

    def rows(self, gaps, events=None):
        """One row per gap: the hour is 01:00 to 02:00 on the third day, and one hour of rain starts `gap` hours after it."""
        return [{"event": (events or list(range(len(gaps))))[i], "deaths": 100 - i, "range": ("2024-01-10 01:00", "2024-01-10 02:00"),
                 "rain": ("2024-01-10 %02d:00" % (2 + g), "2024-01-10 %02d:00" % (3 + g)), "window": "2024-01-08 00:00"} for i, g in enumerate(gaps)]

    def test_all_four_conditions(self):
        # Rain of 1 hour can start at 96 places. The hour 01:00-02:00 on the third day is hours 49 to 50 of the window.
        # A gap of at most 6 h means a start from 42 to 56, 15 places: a chance of 15/96 in each row.
        good = rain_test(self.rows([0] * 10))
        self.assertAlmostEqual(good["chance"][0], 15 / 96)
        self.assertEqual((good["agree"], good["rows"], good["events_agree"], good["events"]), (10, 10, 10, 10))
        self.assertAlmostEqual(good["luck"], (15 / 96) ** 10)
        self.assertTrue(good["usable"])

    def test_half_is_not_more_than_half(self):
        self.assertFalse(rain_test(self.rows([0] * 5 + [7] * 5))["usable"])
        self.assertTrue(rain_test(self.rows([6] * 6 + [7] * 4))["usable"])

    def test_few_rows_or_few_events_fail(self):
        self.assertFalse(rain_test(self.rows([0] * 9))["usable"])
        self.assertFalse(rain_test(self.rows([0] * 10, [1, 2, 3, 4, 5, 5, 5, 5, 5, 5]))["usable"])

    def test_an_event_counts_once_by_its_row_with_most_deaths(self):
        got = rain_test(self.rows([7, 0, 0, 0, 0, 0, 0, 0, 0, 0], [1, 1, 1, 1, 1, 2, 3, 4, 5, 6]))
        self.assertEqual((got["events_agree"], got["events"]), (5, 6))


class StoppingRule(unittest.TestCase):
    def test_twelve_rows_from_eight_events(self):
        eight = [1, 2, 3, 4, 5, 6, 7, 8]
        self.assertEqual(stop(eight + [8] * 4, False), [])
        self.assertEqual(stop(eight + [8] * 3, False), ["11 rows, fewer than 12"])
        self.assertEqual(stop(eight[:7] + [1] * 5, False), ["7 events, fewer than 8"])
        self.assertEqual(stop(eight + [8] * 4, True), ["the two readers differ in more than one third of the rows"])


def on(text):
    """"15 17:00" is 17:00 on 15 February 2022."""
    return datetime.strptime("2022-02-" + text, "%Y-%m-%d %H:%M")


def warning(sent, start, end, level=1, stopped=None, n=1, canceled=True):
    return {"n": n, "sent": on(sent), "start": on(start), "end": on(end), "stopped": stopped and on(stopped), "canceled": bool(stopped) and canceled, "level": level}


class OrderOfWarningAndDisaster(unittest.TestCase):
    A, B = on("15 17:00"), on("15 20:00")

    def label(self, *warnings, level=1):
        return classify(warnings, self.A, self.B, level)["class"]

    def test_sent_before_the_whole_range_and_still_in_force(self):
        got = classify([warning("15 10:25", "15 10:25", "16 10:00")], self.A, self.B)
        self.assertEqual(got["class"], "before")
        self.assertEqual((got["hours_to_start"], got["hours_to_end"]), (6 + 35 / 60, 9 + 35 / 60))

    def test_a_warning_that_ended_does_not_count(self):
        old = warning("14 10:00", "14 10:00", "15 10:00")
        self.assertEqual((self.label(old), classify([old], self.A, self.B)["note"]), ("none", "ended_before"))
        self.assertEqual(self.label(warning("15 10:00", "15 10:00", "15 17:00")), "none")
        self.assertEqual(self.label(warning("15 10:00", "15 10:00", "15 17:01")), "before")

    def test_a_canceled_warning_stops_at_the_cancellation(self):
        self.assertEqual(self.label(warning("15 10:00", "15 10:00", "16 10:00", stopped="15 16:00")), "none")
        self.assertEqual(self.label(warning("15 10:00", "15 10:00", "16 10:00", stopped="15 17:30")), "before")

    def test_a_warning_canceled_before_its_planned_start_was_never_in_force(self):
        self.assertEqual(self.label(warning("15 10:00", "15 19:00", "16 10:00", stopped="15 18:00")), "none")
        self.assertEqual(self.label(warning("15 10:00", "15 19:00", "16 10:00", stopped="15 19:01")), "before")

    def test_a_time_inside_the_range_leaves_the_order_unknown(self):
        for sent in ("15 17:00", "15 18:30", "15 20:00"):
            self.assertEqual(self.label(warning(sent, sent, "16 10:00")), "during")
        self.assertEqual(self.label(warning("15 16:59", "15 17:00", "16 10:00")), "before")

    def test_after_means_up_to_24_hours_after_the_range(self):
        self.assertEqual(self.label(warning("15 20:01", "15 20:01", "16 10:00")), "after")
        self.assertEqual(self.label(warning("16 20:00", "16 20:00", "17 10:00")), "after")
        self.assertEqual(self.label(warning("16 20:01", "16 20:01", "17 10:00")), "none")

    def test_planned_to_start_only_later(self):
        got = classify([warning("15 09:00", "16 00:00", "16 23:59")], self.A, self.B)
        self.assertEqual((got["class"], got["note"]), ("none", "starts_later"))

    def test_the_earliest_order_wins(self):
        before, during, after = warning("15 09:00", "15 09:00", "16 10:00"), warning("15 18:00", "15 18:00", "16 10:00", n=2), warning("15 21:00", "15 21:00", "16 10:00", n=3)
        self.assertEqual([self.label(before, during, after), self.label(during, after), self.label(after)], ["before", "during", "after"])

    def test_a_replacement_within_60_minutes_keeps_the_first_time(self):
        old = warning("15 09:00", "15 09:00", "16 10:00", stopped="15 17:00")
        self.assertEqual(self.label(old, warning("15 18:00", "15 18:00", "16 10:00", n=2)), "before")
        self.assertEqual(self.label(old, warning("15 18:01", "15 18:01", "16 10:00", n=2)), "during")

    def test_the_hours_of_the_warning_in_force_do_not_count_the_ones_it_replaced(self):
        # The rule counts from 09:00. The warning that was in force at the disaster was sent at 16:30.
        old = warning("15 09:00", "15 09:00", "16 10:00", stopped="15 16:00")
        got = classify([old, warning("15 16:30", "15 16:30", "16 10:00", n=2)], self.A, self.B)
        self.assertEqual((got["hours_to_start"], got["hours_to_end"]), (8, 11))
        self.assertEqual(got["in_force_sent"], on("15 16:30"))

    def test_an_update_counts_from_its_own_time(self):
        old = warning("15 09:00", "15 09:00", "16 10:00", stopped="15 16:30", canceled=False)
        got = classify([old, warning("15 16:30", "15 16:30", "16 10:00", n=2)], self.A, self.B)
        self.assertEqual((got["class"], got["hours_to_start"]), ("before", 0.5))

    def test_each_level_is_read_alone(self):
        yellow, red = warning("15 09:00", "15 09:00", "16 10:00"), warning("15 18:00", "15 18:00", "16 10:00", level=3, n=2)
        self.assertEqual([self.label(yellow, red, level=k) for k in (1, 2, 3)], ["before", "during", "during"])


class ReadTheArchive(unittest.TestCase):
    def message(self, n, sent, kind="Alert", event="Chuvas Intensas", onset="2022-02-15T10:25:00-03:00", expires="2022-02-16T10:00:00-03:00", refers=None, towns=(3303906,), severity="Moderate"):
        return {"n": n, "id": f"urn:oid:2.49.0.0.76.0.2022.{n}", "sent": sent, "type": kind, "event": event, "severity": severity, "onset": onset, "expires": expires, "refers": refers, "towns": list(towns)}

    def test_the_time_sent_is_utc_and_the_planned_times_are_local(self):
        got = clean([self.message(1, "2022-02-15T13:25:00-03:00")])[0]
        self.assertEqual((got["sent"], got["start"], got["end"]), (on("15 10:25"), on("15 10:25"), on("16 10:00")))

    def test_a_cancellation_is_not_a_warning_and_takes_the_time_of_the_next_number(self):
        got = clean([
            self.message(1, "2022-02-15T13:25:00-03:00"),
            self.message(2, "2022-02-15T03:00:00-03:00", kind="Cancel", refers="alert,urn:oid:2.49.0.0.76.0.2022.1,2022-02-15"),
            self.message(3, "2022-02-15T17:00:00-03:00", towns=(1302603,)),
        ])
        self.assertEqual([w["n"] for w in got], [1, 3])
        self.assertEqual([w["stopped"] for w in got], [on("15 14:00"), None])
        self.assertEqual([w["canceled"] for w in got], [True, False])

    def test_an_update_without_an_hour_takes_the_time_of_the_next_number_and_says_so(self):
        got = clean([
            self.message(1, "2022-02-15T13:25:00-03:00"),
            self.message(2, "2022-02-15T00:00:00-03:00", kind="Update", refers="alert,urn:oid:2.49.0.0.76.0.2022.1,2022-02-15"),
            self.message(3, "2022-02-15T17:00:00-03:00"),
        ])
        self.assertEqual([(w["sent"], w["exact"]) for w in got], [(on("15 10:25"), True), (on("15 14:00"), False), (on("15 14:00"), True)])

    def test_an_update_ends_the_message_it_replaces(self):
        # Araraquara, 28 December 2022: warnings 41607 and 41609 and the hour of 41610. The flood came between 21:00 and 23:00.
        day = {"onset": "2022-12-28T10:00:00-03:00", "expires": "2022-12-29T10:00:00-03:00", "event": "Tempestade"}
        got = clean([
            self.message(41607, "2022-12-28T12:48:18-03:00", severity="Severe", **day),
            self.message(41609, "2022-12-28T03:00:00-03:00", kind="Update", refers="urn:oid:2.49.0.0.76.0.2022.41607,2022-12-28T03:00:00-03:00", **day),
            self.message(41610, "2022-12-28T12:59:00-03:00", towns=(1302603,), **day),
        ])[:2]
        a, b = datetime(2022, 12, 28, 21), datetime(2022, 12, 28, 23)
        self.assertEqual((got[0]["stopped"], got[0]["canceled"]), (datetime(2022, 12, 28, 9, 59), False))
        self.assertEqual([classify(got, a, b, k)["class"] for k in (1, 2, 3)], ["before", "none", "none"])

    def test_only_rain_messages_stay(self):
        kinds = ["Chuvas Intensas", "Acumulado de Chuva", "Tempestade", "Baixa Umidade", "Vendaval"]
        self.assertEqual([w["n"] for w in clean([self.message(i, "2022-02-15T13:25:00-03:00", event=k) for i, k in enumerate(kinds)])], [0, 1, 2])

    def test_levels(self):
        got = clean([self.message(i, "2022-02-15T13:25:00-03:00", severity=k) for i, k in enumerate(["Moderate", "Severe", "Extreme"])])
        self.assertEqual([w["level"] for w in got], [1, 2, 3])


class WhatIsWritten(unittest.TestCase):
    def test_interval_of_a_share(self):
        # Wilson, 95%: half of 12 goes from 25% to 75%, and 21 of 21 still allows 85%.
        self.assertEqual([round(100 * x) for x in between(6, 12)], [25, 75])
        self.assertEqual([round(100 * x) for x in between(21, 21)], [85, 100])

    def test_a_warning_in_words(self):
        w = dict(warning("15 10:25", "15 10:27", "16 10:00", n=37827), exact=True)
        self.assertEqual(tell(w), "37827 yellow sent 2022-02-15 10:25, from 2022-02-15 10:27 to 2022-02-16 10:00")
        self.assertEqual(tell(dict(w, exact=False, level=3, stopped=on("15 12:00"))), "37827 red sent by 2022-02-15 10:25, from 2022-02-15 10:27 to 2022-02-15 12:00")
        self.assertEqual(tell(dict(w, start=on("15 11:00"), stopped=on("15 10:46"))), "37827 yellow sent 2022-02-15 10:25, never in force")

    def test_an_update_is_in_force_only_from_when_it_was_sent(self):
        w = dict(warning("15 12:00", "15 10:00", "16 10:00", n=5), exact=False)
        self.assertEqual(tell(w), "5 yellow sent by 2022-02-15 12:00, from 2022-02-15 12:00 to 2022-02-16 10:00")


class OrdinaryDays(unittest.TestCase):
    def test_same_calendar_days_of_other_years_away_from_deaths(self):
        days = ordinary_days(datetime(2022, 2, 15), [datetime(2022, 2, 15), datetime(2024, 2, 14)])
        self.assertEqual({d.year for d in days}, {2023, 2024, 2025})
        self.assertEqual((min(days), len([d for d in days if d.year == 2023])), (datetime(2023, 1, 31), 31))
        # 2024: 31 days less the seven from 11 to 17 February.
        self.assertEqual(len([d for d in days if d.year == 2024]), 24)

    def test_the_archive_starts_in_august_2021_and_ends_in_2025(self):
        days = ordinary_days(datetime(2022, 8, 20), [])
        self.assertEqual(min(d for d in days if d.year == 2021), datetime(2021, 8, 10))
        self.assertLessEqual(max(ordinary_days(datetime(2022, 12, 28), [])), datetime(2025, 12, 30))


if __name__ == "__main__":
    unittest.main()
