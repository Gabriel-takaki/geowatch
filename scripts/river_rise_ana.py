"""Replay the gauge-detail rise rule on three years of ANA telemetry, as set out in docs/RIVER_RISE_REPLICATION.md.

python3 scripts/river_rise_ana.py fetch FOLDER         downloads each gauge and period once, one at a time
python3 scripts/river_rise_ana.py check FOLDER SACE    compares ANA with the series that river_rise.py fetch saved in SACE
python3 scripts/river_rise_ana.py study FOLDER         prints the tables and writes docs/river-rise-replication.csv
"""
import bisect
import collections
import csv
import glob
import gzip
import http.client
import os
import random
import re
import statistics
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime

import river_rise as rule

DOCS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs")
GAUGES = os.path.join(DOCS, "river-rise-gauges.csv")
RESULTS = os.path.join(DOCS, "river-rise-replication.csv")
AGENT = "river-rise-study-script/1 (one-off research run)"
SERVICE = "http://telemetriaws1.ana.gov.br/ServiceANA.asmx/"
HOUR, DAY = rule.HOUR, 24 * rule.HOUR
YEARS = ("2023", "2024", "2025")
RECENT = ("30/11/2026", "30/12/2026")
STAGES = ("attention", "alert", "flood")
SEEN = {"86510000", "86472000"}
# Fewer than 95% of the readings that ANA and SACE share are within 1 cm, by check.
UNMATCHED = {"75900000"}
LIMITS = {"episode": 1 / 2, "crossing": 2 / 3}
COVERAGE, STORM_GAP, FEWEST_STORMS, DRAWS = 0.75, 48 * HOUR, 10, 10_000
PAUSE, GIVE_UP = 3, 5
LEVEL = re.compile(
    r"<DataHora>([\d: -]+?)\s*</DataHora>(?:(?!</Dados).)*?<Nivel>\s*(-?[\d.]+)\s*</Nivel>", re.S
)


def clock(stamp):
    return int(datetime.fromisoformat(stamp + "-03:00").timestamp())


def date(stamp):
    return time.strftime("%Y-%m-%d", time.gmtime(stamp - 3 * HOUR))


def observer_time(stamp):
    return (stamp - 3 * HOUR) % DAY in (7 * HOUR, 17 * HOUR)


def gauges():
    with open(GAUGES, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["kind"] = {float(row[stage]): stage for stage in STAGES if row[stage]}
        row["th"] = sorted(row["kind"])
    return rows


def fetch(folder):
    os.makedirs(folder, exist_ok=True)
    tally, failures = collections.Counter(), 0
    telemetry, staff = "DadosHidrometeorologicos", "HidroSerieHistorica"
    parts = [(year, telemetry, f"01/01/{year}", f"31/12/{year}") for year in YEARS]
    parts += [("recent", telemetry, *RECENT), ("staff", staff, "01/01/2023", "31/12/2025")]
    for gauge in gauges():
        for part, operation, first, last in parts:
            path = os.path.join(folder, f"{gauge['code']}-{part}.xml.gz")
            if os.path.exists(path):
                tally["cached"] += 1
                continue
            query = {"codEstacao": gauge["code"], "dataInicio": first, "dataFim": last}
            if operation == staff:
                query |= {"tipoDados": 1, "nivelConsistencia": 1}
            url = f"{SERVICE}{operation}?{urllib.parse.urlencode(query)}"
            try:
                request = urllib.request.Request(url, headers={"User-Agent": AGENT})
                with urllib.request.urlopen(request, timeout=300) as answer:
                    body = answer.read()
                if not body.rstrip().endswith(b"</DataTable>"):
                    raise ValueError("incomplete reply")
            except (OSError, ValueError, http.client.HTTPException) as error:
                tally["failed"] += 1
                failures += 1
                print(gauge["code"], part, error, flush=True)
                if failures == GIVE_UP:
                    sys.exit(f"{dict(tally)}. Stopped after {GIVE_UP} failures in a row. Try later.")
                time.sleep(10 * PAUSE)
                continue
            failures = 0
            with gzip.open(path + ".part", "wb") as out:
                out.write(body)
            os.replace(path + ".part", path)
            tally["saved without data" if b"<ErrorTable" in body else "saved"] += 1
            time.sleep(PAUSE)
    print(dict(tally))


def reply(folder, gauge, part):
    with gzip.open(os.path.join(folder, f"{gauge['code']}-{part}.xml.gz"), "rt", encoding="utf-8") as f:
        return f.read()


def series(folder, gauge, parts):
    readings = {}
    for part in parts:
        for stamp, level in LEVEL.findall(reply(folder, gauge, part)):
            readings[clock(stamp)] = float(level)
    times = sorted(readings)
    return gauge | {"t": times, "v": [readings[x] for x in times]}


def coverage(station, year):
    start, end = clock(f"{year}-01-01 00:00:00"), clock(f"{int(year) + 1}-01-01 00:00:00")
    return len({t // HOUR for t in station["t"] if start <= t < end}) / ((end - start) / HOUR)


def cut(station, start, end):
    lo, hi = bisect.bisect_left(station["t"], start), bisect.bisect_left(station["t"], end)
    return station | {"t": station["t"][lo:hi], "v": station["v"][lo:hi]}


def check(folder, sace):
    saved = {}
    for path in glob.glob(os.path.join(sace, "*.json.gz")):
        record = rule.load(path)
        saved[record["q"]] = record
    counts, differ, apart, total = collections.Counter(), [], [], 0
    for gauge in gauges():
        ours, theirs = series(folder, gauge, ["recent"]), saved.get(gauge["sace"])
        level = dict(zip(ours["t"], ours["v"]))
        shared = [(t, abs(level[t] - v)) for t, v in zip(theirs["t"], theirs["v"]) if t in level] if theirs else []
        if not shared:
            differ.append(f"{gauge['code']} without a shared reading")
            continue
        gaps = [x for _, x in shared]
        apart += [t for t, x in shared if x]
        total += len(shared)
        close = sum(x <= 1 for x in gaps) / len(gaps)
        if close < 0.95:
            differ.append(f"{gauge['code']} {close:.0%} of {len(gaps)} within 1 cm")
        if theirs["th"] != gauge["th"]:
            differ.append(f"{gauge['code']} thresholds {theirs['th']}")
        start, end = max(ours["t"][0], theirs["t"][0]), min(ours["t"][-1], theirs["t"][-1]) + 1
        scored = []
        for name, station in (("ANA", ours), ("SACE", theirs)):
            station = cut(station, start, end)
            displays, episodes, warned = rule.score([station], rule.find_crossings([station])[0], 6, 6)
            scored.append((displays, episodes, warned))
            counts[f"{name} displays"] += len(displays)
            counts[f"{name} episodes"] += len(episodes)
            counts[f"{name} confirmed"] += sum(e[4] for e in episodes)
            counts[f"{name} crossings"] += len(warned)
            counts[f"{name} preceded"] += sum(w[3] is not None for w in warned)
        counts["gauges with the same displays, episodes and crossings"] += scored[0] == scored[1]
        counts["gauges compared"] += 1
    print(f"shared readings {total}, equal {1 - len(apart) / total:.2%};"
          f" {len(apart)} differ, {sum(map(observer_time, apart))} of them at 07:00 or 17:00")
    for name, count in counts.items():
        print(f"{name}: {count}")
    print("to look at:", *differ, sep="\n  ")


def events(stations, displays_episodes_warned):
    _, episodes, warned = displays_episodes_warned
    found = []
    for number, threshold, start, end, confirmed, late in episodes:
        found.append({"what": "episode", "start": start, "end": end, "hit": confirmed, "late": late,
                      "gauge": stations[number], "threshold": threshold})
    for number, threshold, stamp, lead in warned:
        found.append({"what": "crossing", "start": stamp, "end": stamp, "hit": lead is not None,
                      "lead": lead, "gauge": stations[number], "threshold": threshold})
    for event in found:
        event["region"] = event["gauge"]["region"]
        event["stage"] = event["gauge"]["kind"][event["threshold"]]
        event["year"] = date(event["start"])[:4]
    mark_storms(found)
    return found


def mark_storms(found):
    storm, latest = 0, {}
    for event in sorted(found, key=lambda e: (e["region"], e["start"])):
        end = latest.get(event["region"])
        if end is None or event["start"] - end > STORM_GAP:
            storm += 1
        event["storm"] = storm
        latest[event["region"]] = max(end or 0, event["end"])


def interval(found, what):
    storms = collections.defaultdict(lambda: [0, 0])
    for event in found:
        if event["what"] == what:
            storms[event["storm"]][0] += event["hit"]
            storms[event["storm"]][1] += 1
    if len(storms) < FEWEST_STORMS:
        return None
    pick, pairs = random.Random(2026).choices, list(storms.values())
    shares = []
    for _ in range(DRAWS):
        hits, tried = zip(*pick(pairs, k=len(pairs)))
        shares.append(sum(hits) / sum(tried))
    shares.sort()
    return rule.quantile(shares, 0.025), rule.quantile(shares, 0.975)


def share(found, what):
    chosen = [e for e in found if e["what"] == what]
    hits = sum(e["hit"] for e in chosen)
    if not chosen:
        return "none"
    limits = interval(chosen, what)
    limits = f"{limits[0]:.0%}-{limits[1]:.0%}" if limits else "too few storms"
    return f"{hits} of {len(chosen)} ({hits / len(chosen):.1%}, {limits})"


def line(label, found):
    leads = sorted(e["lead"] for e in found if e["what"] == "crossing" and e["hit"])
    late = sum(e["late"] for e in found if e["what"] == "episode")
    spread = "-"
    if leads:
        spread = f"{statistics.median(leads):.1f} h ({rule.quantile(leads, .25):.1f}-{rule.quantile(leads, .75):.1f})"
    print(f"| {label} | {share(found, 'episode')} | {late} | {share(found, 'crossing')} | {spread}"
          f" | {len({e['storm'] for e in found})} |")


def header(first):
    print(f"\n| {first} | Episodes confirmed (95% interval) | Of those, late |"
          " Crossings preceded (95% interval) | Median lead (quartiles) | Storms |"
          "\n| --- | --- | --- | --- | --- | --- |")


def measure(stations, window=6, horizon=6, **options):
    crossings, _, left_out, _ = rule.find_crossings(stations)
    scored = rule.score(stations, crossings, window, horizon, **options)
    return scored, events(stations, scored), left_out


def shifted(station, cm):
    return station | {"th": [x + cm for x in station["th"]],
                      "kind": {x + cm: name for x, name in station["kind"].items()}}


def sensor_step(event):
    t, v = event["gauge"]["t"], event["gauge"]["v"]
    lo = bisect.bisect_left(t, event["start"] - DAY)
    hi = bisect.bisect_right(t, event["end"] + DAY)
    return any(
        abs(v[k] - v[k - 1]) > rule.STEP and t[k] - t[k - 1] <= 90 * 60 for k in range(lo + 1, hi)
    )


def staff_readings(folder, gauge):
    found = {}
    for month in reply(folder, gauge, "staff").split("<SerieHistorica ")[1:]:
        stamp = re.search(r"<DataHora>(\d{4}-\d\d)-01 (\d\d:\d\d:\d\d)", month)
        if not stamp or "<MediaDiaria>0<" not in month:
            continue
        for day, level in re.findall(r"<Cota(\d\d)>\s*(-?[\d.]+)\s*</Cota", month):
            try:
                found[clock(f"{stamp[1]}-{day} {stamp[2]}")] = float(level)
            except ValueError:
                continue
    return found


def beside(level, stamp):
    """The telemetry around a stamp. At 07:00 and 17:00 itself, ANA often carries an observer entry instead."""
    found = [level[stamp + m * 60] for m in (-30, -15, 15, 30) if stamp + m * 60 in level]
    return statistics.median(found) if len(found) >= 2 else None


def without_observer_entries(station):
    kept = [(t, v) for t, v in zip(station["t"], station["v"]) if not observer_time(t)]
    return station | {"t": [t for t, _ in kept], "v": [v for _, v in kept]}


def compare_staff(folder, station):
    """The monthly median of telemetry minus staff gauge, and the hour shift at which the two agree best."""
    staff, level = staff_readings(folder, station), dict(zip(station["t"], station["v"]))
    months = collections.defaultdict(list)
    for stamp, value in staff.items():
        here = beside(level, stamp)
        if here is not None:
            months[date(stamp)[:7]].append(here - value)
    offsets = {m: statistics.median(d) for m, d in months.items() if len(d) >= 10}
    misses = {}
    for hours in range(-3, 4):
        gaps = [(beside(level, s + hours * HOUR), x) for s, x in staff.items()]
        gaps = [here - x for here, x in gaps if here is not None]
        if len(gaps) >= 100:
            middle = statistics.median(gaps)
            misses[hours] = statistics.fmean(min(abs(g - middle), 100) for g in gaps)
    return offsets, min(misses, key=lambda h: (misses[h], abs(h))) if misses else None


def rises(station, i):
    """The six-hour change here and at the gauge upstream, when the rule would show both."""
    upper = station["upper"]
    j = bisect.bisect_right(upper["t"], station["t"][i]) - 1
    if j < 0 or station["t"][i] - upper["t"][j] > 45 * 60:
        return None
    found = [rule.change(station["t"], station["v"], i), rule.change(upper["t"], upper["v"], j)]
    return [f["net"] for f in found] if all(f and f["shown"] for f in found) else None


def fit(station, end):
    """Least squares without an intercept: the rise in the next 1 to 6 h from the two six-hour changes."""
    t, v = station["t"], station["v"]
    sums = {h: [0.0] * 5 for h in range(1, 7)}
    for i in rule.hourly(t):
        if t[i] >= end - 7 * HOUR:
            break
        found = rises(station, i)
        if not found or max(map(abs, found)) < rule.FLOOR:
            continue
        own, up = found
        for h, total in sums.items():
            k = bisect.bisect_left(t, t[i] + h * HOUR)
            if t[k] - t[i] <= h * HOUR + 30 * 60:
                rise = v[k] - v[i]
                for n, x in enumerate((own * own, own * up, up * up, own * rise, up * rise)):
                    total[n] += x
    both, alone = {}, {}
    for h, (aa, ab, bb, ay, by) in sums.items():
        spare = aa * bb - ab * ab
        both[h] = ((ay * bb - by * ab) / spare, (by * aa - ay * ab) / spare) if spare else (0, 0)
        alone[h] = (ay / aa if aa else 0, 0)
    return both, alone


def fitted(station, i, window, horizon, weights):
    level = station["v"][i]
    target = next((x for x in station["th"] if x > level), None)
    found = rises(station, i) if target is not None else None
    if not found:
        return None
    for h, (own, up) in station[weights].items():
        if level + own * found[0] + up * found[1] >= target:
            return (target, h) if rule.DELAY < h <= horizon else None
    return None


def compare_upstream(stations):
    """Pairs are neighbours on a river: ANA codes on one river grow downstream."""
    split = clock("2024-01-01 00:00:00")
    pairs, previous = [], {}
    for station in sorted(stations, key=lambda s: s["code"]):
        river = station["basin"], station["river"]
        upper = previous.get(river)
        previous[river] = station
        if upper:
            lower = station | {"upper": upper}
            both, alone = fit(lower, split)
            pairs.append(cut(lower, split, 1 << 40) | {"both": both, "alone": alone})
    print(f"\n{len(pairs)} pairs, upstream to downstream: "
          + "; ".join(f"{p['upper']['name']} to {p['name']}" for p in pairs))
    header("2024 and 2025, gauges with one upstream")
    line("Frozen rule", measure(pairs)[1])
    line("Fitted on 2023, own and upstream change", measure(pairs, project=fitted, weights="both")[1])
    line("Fitted on 2023, own change only", measure(pairs, project=fitted, weights="alone")[1])


def study(folder):
    everything = [series(folder, gauge, YEARS) for gauge in gauges()]
    for station in everything:
        station["covered"] = [coverage(station, year) for year in YEARS]
    full = [s for s in everything if min(s["covered"]) >= COVERAGE and s["code"] not in UNMATCHED]
    stations = [s for s in full if s["code"] not in SEEN]
    seen = [s for s in everything if s["code"] in SEEN]
    basins = collections.Counter(s["basin"] for s in stations)
    print(f"candidates {len(everything)}, with {COVERAGE:.0%} of the hours of each year {len(full)},"
          f" in the main sample {len(stations)} {dict(basins)}, readings {sum(len(s['t']) for s in stations)}")
    for station in everything:
        if station not in full:
            print("  left out", station["code"], station["name"],
                  " ".join(f"{share:.0%}" for share in station["covered"]),
                  "no match with SACE" if station["code"] in UNMATCHED else "")

    scored, found, left_out = measure(stations)
    print(f"candidate crossings left out: {dict(left_out)}")
    crossings = [e for e in found if e["what"] == "crossing"]
    days = collections.Counter(date(e["start"]) for e in crossings)
    print(f"crossings {len(crossings)} at {len({e['gauge']['code'] for e in crossings})} gauges on"
          f" {len(days)} days, the four busiest hold {sum(n for _, n in days.most_common(4))}")

    header("Main sample")
    line("All", found)
    for title, key, values in (("Threshold", "stage", STAGES), ("Year", "year", YEARS)):
        header(title)
        for value in values:
            line(value, [e for e in found if e[key] == value])
    header("Basin")
    for basin in sorted(basins):
        line(basin, [e for e in found if e["gauge"]["basin"] == basin])
    header("Gauge")
    for station in stations:
        line(f"{station['name']} ({station['code']})", [e for e in found if e["gauge"] is station])
    print()
    for what, limit in LIMITS.items():
        hits = {s["code"]: [e["hit"] for e in found if e["gauge"] is s and e["what"] == what] for s in stations}
        rest = [[x for code in hits if code != left for x in hits[code]] for left in hits]
        shares = [sum(x) / len(x) for x in rest]
        enough = {s["code"]: s["name"] for s in stations if len(hits[s["code"]]) >= 10}
        under = [name for code, name in enough.items() if sum(hits[code]) / len(hits[code]) < limit]
        print(f"{what}s: leaving out one gauge at a time gives {min(shares):.1%} to {max(shares):.1%};"
              f" {len(under)} of {len(enough)} gauges with ten or more are under the limit: {', '.join(under)}")

    print("\nwindow horizon | as in docs/RIVER_RISE.md")
    print(f"   6 h     6 h | {rule.row(*rule.totals(*scored))}")
    for window in (3, 12):
        print(f"  {window:2d} h     6 h | {rule.row(*rule.totals(*measure(stations, window)[0]))}")

    header("Sensitivity")
    line("Main sample", found)
    line("Without events near a step over 100 cm", [e for e in found if not sensor_step(e)])
    offsets, shifts, checked = {}, collections.Counter(), collections.Counter()
    for station in stations:
        offsets[station["code"]], shift = compare_staff(folder, station)
        shifts[f"{shift:+d} h"] += 1
    for event in found:
        offset = offsets[event["gauge"]["code"]].get(date(event["start"])[:7])
        event["staff"] = "none" if offset is None else "agrees" if abs(offset) <= 10 else "differs"
        checked[event["staff"]] += 1
    line("Only months where the staff gauge agrees within 10 cm", [e for e in found if e["staff"] == "agrees"])
    for cm in (-50, 50):
        line(f"Every threshold {cm:+d} cm", measure([shifted(s, cm) for s in stations])[1])
    line("With Muçum and Linha José Júlio", measure(stations + seen)[1])
    apart = measure(seen)[1]
    for station in seen:
        line(f"{station['name']} alone", [e for e in apart if e["gauge"] is station])
    line("Every candidate, whatever its coverage", measure(everything)[1])
    line("Without the 07:00 and 17:00 readings (added later)",
         measure([without_observer_entries(s) for s in stations])[1])
    months = [abs(x) for by_month in offsets.values() for x in by_month.values()]
    print(f"\nstaff gauge: {sum(bool(o) for o in offsets.values())} of {len(stations)} gauges,"
          f" {len(months)} gauge-months, median offset over 10 cm in {sum(x > 10 for x in months)};"
          f" events by month checked {dict(checked)}")
    print(f"hour shift with the best agreement, gauges: {dict(shifts)}")

    compare_upstream(stations)

    with open(RESULTS, "w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["code", "name", "basin", "year", "threshold", "level_cm", "hours_covered",
                      "episodes", "confirmed", "late", "crossings", "preceded", "median_lead_h"])
        for station in stations:
            for year, covered in zip(YEARS, station["covered"]):
                for level, stage in station["kind"].items():
                    cell = [e for e in found if e["gauge"] is station and e["year"] == year and e["stage"] == stage]
                    episodes = [e for e in cell if e["what"] == "episode"]
                    met = [e for e in cell if e["what"] == "crossing"]
                    leads = [e["lead"] for e in met if e["hit"]]
                    out.writerow([station["code"], station["name"], station["basin"], year, stage, f"{level:g}",
                                  f"{covered:.3f}", len(episodes), sum(e["hit"] for e in episodes),
                                  sum(e["late"] for e in episodes), len(met), len(leads),
                                  f"{statistics.median(leads):.2f}" if leads else ""])


def main():
    commands = {"fetch": (fetch, 1), "check": (check, 2), "study": (study, 1)}
    command, count = commands.get(sys.argv[1] if len(sys.argv) > 1 else "", (None, 0))
    if not command or len(sys.argv) != 2 + count:
        sys.exit(__doc__)
    command(*sys.argv[2:])


if __name__ == "__main__":
    main()
