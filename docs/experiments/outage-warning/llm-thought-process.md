# Can a weather forecast warn of large power outages 24 to 48 hours ahead?

Only in part, and mainly in the South and Southeast of Brazil: there, a plain wind forecast found 26% of large outage days one day ahead (4% by chance), and only 14% of its alerts were right.

## Question

patrickpassosb asked this in [issue 66](https://github.com/Tokens4Humanity/geowatch/issues/66). Their [first study](https://github.com/patrickpassosb/santo-andre-energy), in Santo André, found a tie between a wind rule and larger models. This test covers 52 other cities, with ANEEL outage records and archived GFS forecasts ([published result](https://github.com/Tokens4Humanity/geowatch/issues/66#issuecomment-8195876436)).

An AI model (Claude Opus 5.6) did the 52-city analysis and wrote the record below (`@Eduardo-Ferraz`, [RECORD.md](https://github.com/Eduardo-Ferraz/geowatch/blob/pr-images/outage-warning/RECORD.md)). No person has checked it.

A day is large when hours without power per customer pass the level that the city exceeded on 2% of days in 2024. Alert levels were also set on 2024, for about 10 alerts a year per city. The test covers January 2025 to October 2026.

## Experiments

Run `python test.py cities.json daily.csv forecasts.csv` (needs numpy) in the [evidence folder](https://github.com/Eduardo-Ferraz/geowatch/tree/48fe6382c5a2cd8d42bcdd6d6e309296d57d97ba/outage-warning). [Results](https://github.com/Eduardo-Ferraz/geowatch/blob/48fe6382c5a2cd8d42bcdd6d6e309296d57d97ba/outage-warning/output.txt) for all 52 cities, 24 hours ahead (48 in brackets):

| Approach | Large days found | Alerts right | Decision |
| --- | ---: | ---: | --- |
| Highest wind gust of the day | 19% (19%) | 11% (11%) | Keep |
| Total rain of the day | 9% (11%) | 8% (8%) | Drop, but retest in the Northeast (found 16%, wind 7%) |
| Wind, rain and storm energy (logistic regression) | 21% (18%) | 14% (13%) | No clear gain: +1 point found (−2 to +5) |

- **Where wind fails:** in the 19 other cities it found 4% (3% by chance).
- **Worst days:** above five times the level, in the South and Southeast, 24 of 46 had an alert, 16 of them in three stormy weeks. This figure and the regional grouping were looked at after the result: treat both as leads.
- **Cities removed for holes in the ANEEL records:** three northern and Minas Gerais cities had years without rows, the federal capital jumped from 3 to 275 interruptions a day, and four northeastern and northern capitals replaced their electrical sets (full exclusion list in the evidence folder).
- **Holes that remain:** 17 of the 52 cities lack one or two whole months, counted as no outage. [Without those months](https://github.com/Eduardo-Ferraz/geowatch/blob/pr-images/outage-warning/without_empty_months.txt) every figure in the table stays within one point.

## Recommendation applied in Geowatch

- Use the plain wind rule only in the South and Southeast, with two calibrated 2024 levels per city (24h and 48h) stored in `src/outage-warning-br.json` (34 cities across 6 states: the 33 validated cities from the multi-city test plus Santo André, using the exact same `10/366` 2024 rank selector as `test.py` via `scripts/outage_warning.py`, spanning `30.6–67.0 km/h`).
- Keep the page copy blunt: a large outage is more likely when strong wind is forecast, but most alerts pass without one.
- Never show a day without an alert as safe, and surface the miss rate directly on quiet days: about three in four large outage days there had none.
- Do not trigger email or push notifications from this model forecast, and do not retry GFS rain or storm energy on these data unless new evidence puts the gain cleanly above zero.
- Not yet tested at scale: other global weather models (such as ICON) or local Doppler radar for small summer downbursts.
