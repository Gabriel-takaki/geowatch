"""Was INMET's rain warning sent before, during or after the disaster?

Usage: python3 scripts/rain_warnings.py [warnings.jsonl.xz]

Reads scripts/rain-disasters.csv, the 34 rain disasters with most deaths in Brazil from August 2021 to 2025 with the
hours that two readers found for each one, and the copy of INMET's warnings by Eduardo-Ferraz, which it downloads if no
file is given (6.8 MB). Writes docs/rain-warnings.csv and prints every number in docs/RAIN_WARNINGS.md, which has the
rule and the limits. Times are in Brasilia time. It needs only the Python standard library.
"""

import csv
import hashlib
import json
import lzma
import re
import sys
import urllib.request
from bisect import bisect_left
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = "https://raw.githubusercontent.com/Eduardo-Ferraz/geowatch/abafdfd4600187539cc733176918dae0d465052d/rain-warnings/warnings.jsonl.xz"
ARCHIVE_SHA256 = "e9a664efae89f83df1d73ae19a90cb2e62e5ea45175d03fb60e6a61cabcd7d2d"
MAIN = "landslide or flash flood"
MAX_WIDTH, NEAR, AGREE = 12, 1, 6
WINDOW = 96
HOUR = timedelta(hours=1)
RAIN = {"Chuvas Intensas", "Acumulado de Chuva", "Tempestade"}
LEVELS = {"Moderate": 1, "Severe": 2, "Extreme": 3}
COLORS = {1: "yellow", 2: "orange", 3: "red"}
SHOWN = {1: "any", 2: "orange_or_red", 3: "red"}
FIRST_DAY, LAST_DAY = datetime(2021, 8, 10), datetime(2025, 12, 30)


def at(text):
    return datetime.strptime(text, "%Y-%m-%d %H:%M")


def hours(a, b):
    return (at(b) - at(a)).total_seconds() / 3600


def rain_gap(a, b):
    """Hours between two ranges, zero if they overlap or touch."""
    return max(0, hours(a[1], b[0]), hours(b[1], a[0]))


def found(reading):
    """A reader found an hour if there is a start and an end, and they are not the whole day."""
    return bool(reading["start"] and reading["end"]) and hours(reading["start"], reading["end"]) < 24


def join(first, second, accepted=None):
    """Section 6 of the rule. `accepted` is the check of the source when only one reader found an hour."""
    got = [r for r in (first, second) if found(r)]
    if not got:
        return {"range": None, "how": "no hour"}
    ranges = [(r["start"], r["end"]) for r in got]
    how = "both"
    if len(got) == 1:
        how = "one reader"
        if not accepted:
            return {"range": None, "how": how}
    elif rain_gap(*ranges) > NEAR:
        how = "readers differ"
        if first["level"] == second["level"]:
            return {"range": None, "how": how}
        ranges = [ranges[0] if first["level"] < second["level"] else ranges[1]]
    joined = min(r[0] for r in ranges), max(r[1] for r in ranges)
    if hours(*joined) > MAX_WIDTH:
        return {"range": None, "how": "too wide"}
    return {"range": joined, "how": how}


def readers_differ(pairs):
    """Rows more than 1 hour apart, rows where both found an hour, and whether that is more than one third."""
    both = [(a, b) for a, b in pairs if found(a) and found(b)]
    apart = sum(rain_gap((a["start"], a["end"]), (b["start"], b["end"])) > NEAR for a, b in both)
    return apart, len(both), 3 * apart > len(both)


def chance_by_luck(row):
    """Share of the places in the 96 hours where the rain range would agree with the documented hour."""
    a, b = (hours(row["window"], t) for t in row["range"])
    length = round(hours(*row["rain"]))
    places = range(WINDOW - length + 1)
    return sum(max(0, s - b, a - s - length) <= AGREE for s in places) / len(places)


def at_least(wanted, chances):
    """Probability of at least `wanted` successes when each has its own chance."""
    odds = [1.0]
    for p in chances:
        odds = [(odds[k] if k < len(odds) else 0) * (1 - p) + (odds[k - 1] * p if k else 0) for k in range(len(odds) + 1)]
    return sum(odds[wanted:])


def largest_of_each_event(rows):
    best = {}
    for r in rows:
        if r["event"] not in best or r["deaths"] > best[r["event"]]["deaths"]:
            best[r["event"]] = r
    return list(best.values())


def rain_test(rows):
    """Section 8 of the rule: may the hours of rain place a disaster in time? All four must hold."""
    agrees = lambda r: rain_gap(r["range"], r["rain"]) <= AGREE
    events = largest_of_each_event(rows)
    agree, events_agree = sum(map(agrees, rows)), sum(map(agrees, events))
    chance = [chance_by_luck(r) for r in rows]
    luck = at_least(agree, chance)
    usable = len(rows) >= 10 and len(events) >= 6 and 2 * agree > len(rows) and 2 * events_agree > len(events) and luck <= 0.05
    return {"rows": len(rows), "agree": agree, "events": len(events), "events_agree": events_agree, "chance": chance, "luck": luck, "usable": usable}


def stop(events, differ):
    """Section 9 of the rule: reasons not to publish any before or after, from the event of each documented row."""
    reasons = []
    if len(events) < 12:
        reasons.append(f"{len(events)} rows, fewer than 12")
    if len(set(events)) < 8:
        reasons.append(f"{len(set(events))} events, fewer than 8")
    if differ:
        reasons.append("the two readers differ in more than one third of the rows")
    return reasons


def clock(text, year=None):
    """A few hours are written as 24:00:00 or 10:0:00."""
    found_year, month, day, hour, *rest = map(int, re.findall(r"\d+", text[:-6]))
    return datetime(year or found_year, month, day, hour % 24, *rest) + timedelta(days=hour // 24)


def clean(messages, shift=3, updates_end=True):
    """Rain warnings in Brasilia time, in the order of their numbers, with the time when each was canceled or replaced.

    `sent` is in UTC with a Brasilia label, so 3 hours come off. The planned start and end are local.
    A message without an hour takes the time of the next number that has one: never earlier than the true time.
    An update ends the message it refers to, as in the CAP format. `updates_end=False` keeps both in force.
    """
    rows = sorted((m for m in messages if "id" in m), key=lambda m: m["n"])
    has_hour = lambda m: m["sent"][11:19] not in ("00:00:00", "03:00:00")
    timed = [(m["n"], clock(m["sent"]) - timedelta(hours=shift)) for m in rows if has_hour(m)]
    numbers = [n for n, _ in timed]
    out, stopped, canceled = [], {}, set()
    for m in rows:
        sent = timed[min(bisect_left(numbers, m["n"]), len(timed) - 1)][1]
        if m["type"] == "Cancel" or m["type"] == "Update" and updates_end:
            for old in set(re.findall(r"urn:oid:[\w.]+", m["refers"] or "")) - {m["id"]}:
                if old not in stopped and m["type"] == "Cancel":
                    canceled.add(old)
                stopped.setdefault(old, sent)
        if m["type"] != "Cancel" and m["event"] in RAIN:
            start, end = clock(m["onset"]), clock(m["expires"])
            if abs(start - sent) > timedelta(days=31):  # a year typed as 0024
                start = clock(m["onset"], sent.year)
            if not start < end <= start + timedelta(days=31):  # a few ends are mistyped
                end = start + timedelta(days=1)
            out.append({"n": m["n"], "id": m["id"], "sent": sent, "exact": has_hour(m), "start": start, "end": end, "level": LEVELS[m["severity"]], "event": m["event"], "towns": m["towns"]})
    for w in out:
        w["stopped"], w["canceled"] = stopped.get(w["id"]), w["id"] in canceled
    return out


def starts_near(messages):
    """Of the rain messages with an hour in each year, the share that starts at most 30 minutes from it, with and without the 3 hours off."""
    near = lambda shift: [(w["sent"].year, abs(w["start"] - w["sent"]) <= HOUR / 2) for w in clean(messages, shift) if w["exact"]]
    shares = [near(3), near(0)]
    years = sorted({year for year, _ in shares[0] if year <= LAST_DAY.year})
    return {y: (sum(year == y for year, _ in shares[0]), *(sum(hit for year, hit in s if year == y) / sum(year == y for year, _ in s) for s in shares)) for y in years}


def over(w):
    """When a warning stops: its planned end, or the message that cancels or replaces it if that comes first."""
    return min(w["end"], w["stopped"] or w["end"])


def replacements(warnings):
    """Groups of warnings that count as one: each was sent within 60 minutes of the cancellation of an earlier one."""
    groups = []
    for w in sorted(warnings, key=lambda w: w["n"]):
        group = next((g for g in groups if any(o["canceled"] and abs(w["sent"] - o["stopped"]) <= HOUR for o in g)), None)
        if group:
            group.append(w)
        else:
            groups.append([w])
    return groups


def classify(warnings, a, b, level=1):
    """Section 10 of the rule: was a warning sent before, during or after the range from a to b, or was there none?"""
    # No warning lasts more than 31 days, so older ones cannot matter.
    warnings = [w for w in warnings if w["level"] >= level and a - timedelta(days=31) <= w["sent"] <= b + 25 * HOUR]
    in_force = lambda w: w["start"] <= b and over(w) > max(a, w["start"])
    first = [min(w["sent"] for w in g) for g in replacements(warnings) if any(map(in_force, g))]
    if first and min(first) < a:
        sent = min(first)
        own = min((w["sent"] for w in warnings if in_force(w) and w["sent"] < a), default=sent)
        return {"class": "before", "note": "", "sent": sent, "in_force_sent": own, "hours_to_start": (a - sent) / HOUR, "hours_to_end": (b - sent) / HOUR}
    notes = []
    if any(a - 72 * HOUR <= w["sent"] < a and over(w) <= a for w in warnings):
        notes.append("ended_before")
    if any(w["sent"] < a and w["start"] > b for w in warnings):
        notes.append("starts_later")
    during = [w["sent"] for w in warnings if a <= w["sent"] <= b and in_force(w)]
    after = [w["sent"] for w in warnings if b < w["sent"] <= b + 24 * HOUR]
    name, sent = ("during", min(during)) if during else ("after", min(after)) if after else ("none", None)
    return {"class": name, "note": " ".join(notes), "sent": sent, "hours_to_start": None, "hours_to_end": None}


def ordinary_days(day, deaths):
    """The same 31 calendar days in the other years of the archive, more than 3 days from any record with deaths."""
    out = []
    for year in range(FIRST_DAY.year, LAST_DAY.year + 1):
        if year != day.year:
            middle = datetime(year, day.month, min(day.day, 28) if day.month == 2 else day.day)
            out += [middle + timedelta(days=k) for k in range(-15, 16)]
    return [d for d in out if FIRST_DAY <= d <= LAST_DAY and all(abs(d - x) > timedelta(days=3) for x in deaths)]


def between(hits, n):
    """95% Wilson interval of a share."""
    z, p = 1.959964, hits / n
    middle, half = p + z * z / (2 * n), z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5
    return (middle - half) / (1 + z * z / n), (middle + half) / (1 + z * z / n)


def tell(w):
    """One warning as written in the table."""
    text = f"{w['n']} {COLORS[w['level']]} sent{'' if w['exact'] else ' by'} {w['sent']:%Y-%m-%d %H:%M}, "
    start, end = max(w["start"], w["sent"]), over(w)
    return text + (f"from {start:%Y-%m-%d %H:%M} to {end:%Y-%m-%d %H:%M}" if start < end else "never in force")


def reading(row, who):
    return {"start": row[f"reader{who}_start"], "end": row[f"reader{who}_end"], "level": int((row[f"reader{who}_sources"] or "9")[0])}


def by_town(messages, codes, **how):
    towns = {c: [] for c in codes}
    for w in clean(messages, **how):
        for c in codes & set(w["towns"]):
            towns[c].append(w)
    return towns


def result(row, warnings):
    """One line of the table: the hour, the class at each level, the ordinary days and every warning around the disaster."""
    joined = join(reading(row, 1), reading(row, 2), {"accepted": True, "refused": False}.get(row["check"]))
    found_hour = joined["range"]
    a, b = map(at, found_hour or (row["record_date"] + " 00:00", row["record_date"] + " 00:00"))
    if not found_hour:
        b += timedelta(days=1)
    out = {k: row[k] for k in ("row", "town", "state", "event", "record_date", "deaths", "group")}
    how = {"both": "both readers", "one reader": f"one reader, source {row['check']}"}.get(joined["how"], joined["how"])
    out |= {"start": found_hour and found_hour[0], "end": found_hour and found_hour[1], "hour_from": how}
    used = [w for i in (1, 2) if row[f"reader{i}_start"] for w in row[f"reader{i}_sources"].split() if len(w) > 1]
    out["sources"] = " ".join(dict.fromkeys(used))
    midnight = a.replace(hour=0, minute=0)
    days = ordinary_days(midnight, [datetime.strptime(d, "%Y-%m-%d") for d in row["deadly_dates"].split()] + [midnight]) if found_hour else []
    for level, name in SHOWN.items():
        got = classify(warnings, a, b, level)
        usual = [classify(warnings, d + (a - midnight), d + (b - midnight), level)["class"] == "before" for d in days]
        out[name] = got["class"] if found_hour else "unknown"
        out[name + "_note"] = got["note"] if found_hour else ""
        for column, sent in {"_hours_before": "in_force_sent", "_hours_before_by_rule": "sent"}.items():
            out[name + column] = f"{(a - got[sent]) / HOUR:.1f} to {(b - got[sent]) / HOUR:.1f}" if found_hour and got["class"] == "before" else ""
        out[name + "_ordinary"] = f"{sum(usual) / len(usual):.3f}" if usual else ""
    out["ordinary_days"] = len(days) or ""
    out["warnings"] = "; ".join(tell(w) for w in warnings if over(w) > a - timedelta(days=3) and w["sent"] <= b + timedelta(days=1))
    return out


def main(path=None):
    data = Path(path).read_bytes() if path else urllib.request.urlopen(ARCHIVE, timeout=120).read()
    if hashlib.sha256(data).hexdigest() != ARCHIVE_SHA256:
        raise SystemExit("This is not the copy of the warnings that the study used.")
    messages = [json.loads(line) for line in lzma.decompress(data).decode().splitlines()]
    with open(ROOT / "scripts/rain-disasters.csv", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    codes = {int(r["ibge_code"]) for r in rows}
    towns = by_town(messages, codes)
    table = [result(r, towns[int(r["ibge_code"])]) for r in rows]
    apart, both, differ = readers_differ([(reading(r, 1), reading(r, 2)) for r in rows])
    documented = [r for r in table if r["group"] == MAIN and r["start"]]
    print(f"{both} rows with an hour from both readers, {apart} more than {NEAR} h apart")
    print(f"{MAIN}: {len(documented)} of {sum(r['group'] == MAIN for r in table)} rows with an hour, from {len({r['event'] for r in documented})} events")
    reasons = stop([r["event"] for r in documented], differ)
    if reasons:
        raise SystemExit("No before or after is published: " + ", ".join(reasons))

    kinds = Counter((m["event"], m["type"]) for m in messages if "id" in m)
    print("messages about rain:", {k: v for k, v in kinds.items() if k[0] in RAIN})
    print("other messages:", dict(Counter(m["event"] for m in messages if "id" in m and m["event"] not in RAIN)))
    print("rain messages of each year with the planned start at most 30 minutes from the time sent:")
    for year, (n, less, label) in starts_near(messages).items():
        print(f"  {year}: {n} messages, {less:.0%} if 3 hours come off and {label:.0%} if the label is right")
    source = {r["row"]: r for r in rows}
    warned = lambda r: towns[int(source[r["row"]]["ibge_code"])]
    compared = [{"event": r["event"], "deaths": int(r["deaths"]), "range": (r["start"], r["end"]), "rain": (source[r["row"]]["rain_start"], source[r["row"]]["rain_end"]),
                 "window": f"{datetime.strptime(r['record_date'], '%Y-%m-%d') - timedelta(days=2):%Y-%m-%d %H:%M}"} for r in documented]
    rain = rain_test(compared)
    print(f"rain within {AGREE} h of the hour in {rain['agree']} of {rain['rows']} rows and {rain['events_agree']} of {rain['events']} events, by luck {rain['luck']:.1g}, usable: {rain['usable']}")

    others = {"the hours read as written, 3 h later": {"shift": 0}, "3 h earlier": {"shift": 6}, "an update does not end the message it replaces": {"updates_end": False}}
    again = {name: by_town(messages, codes, **how) for name, how in others.items()}
    largest = largest_of_each_event([{**r, "deaths": int(r["deaths"])} for r in documented])
    for level, name in SHOWN.items():
        hits, events = (sum(r[name] == "before" for r in some) for some in (documented, largest))
        share = lambda k, n: f"{k} of {n} ({between(k, n)[0]:.0%} to {between(k, n)[1]:.0%})"
        usual = sum(float(r[name + "_ordinary"]) for r in documented) / len(documented)
        print(f"{name}: {dict(Counter(r[name] for r in documented))}, before in {share(hits, len(documented))}, by event {share(events, len(largest))}, on ordinary days {usual:.1%}")
        for other, warnings in again.items():
            changed = [(r["town"], c) for r in documented if (c := classify(warnings[int(source[r["row"]]["ibge_code"])], at(r["start"]), at(r["end"]), level)["class"]) != r[name]]
            print(f"  {other}: {len(changed)} rows change", changed)
        # The sources do not agree on the day of the landslide of Roca Sales.
        rest = [r for r in documented if r["town"] != "Roca Sales"]
        rest_events = largest_of_each_event([{**r, "deaths": int(r["deaths"])} for r in rest])
        print("  without Roca Sales:", *(f"{sum(r[name] == 'before' for r in some)} of {len(some)}" for some in (rest, rest_events)))
        # Discussion 19 counts by day.
        for some in (table, documented):
            days = [(warned(r), at(r["record_date"] + " 00:00")) for r in some]
            print(f"  in force at some hour of the recorded day: {sum(classify(w, d, d + 24 * HOUR - timedelta(minutes=1), level)['class'] in ('before', 'during') for w, d in days)} of {len(some)}")
    print("with the hours that were refused:")
    for r in rows:
        if r["check"] == "refused":
            a, b = (at(r["reader1_" + end] or r["reader2_" + end]) for end in ("start", "end"))
            print(f"  {r['town']}, {a:%Y-%m-%d %H:%M} to {b:%H:%M}:", {n: classify(warned(r), a, b, k)["class"] for k, n in SHOWN.items()})
    print("hour from the rain, 6 h wider on each side:")
    for r in table:
        if r["group"] == MAIN and not r["start"] and rain["usable"]:
            a, b = at(source[r["row"]]["rain_start"]) - AGREE * HOUR, at(source[r["row"]]["rain_end"]) + AGREE * HOUR
            print(f"  {r['town']}, {a:%Y-%m-%d %H:%M} to {b:%Y-%m-%d %H:%M}:", {n: classify(warned(r), a, b, k)["class"] for k, n in SHOWN.items()})
    with open(ROOT / "docs/rain-warnings.csv", "w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, table[0].keys(), lineterminator="\n")
        out.writeheader()
        out.writerows(table)


if __name__ == "__main__":
    main(*sys.argv[1:])
