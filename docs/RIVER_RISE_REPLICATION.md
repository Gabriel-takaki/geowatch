# River rate of rise: the same rule on three more years

[RIVER_RISE.md](RIVER_RISE.md) chose the projection rule on the same download that scored it, and says to expect worse results on new data.
It also says when the projection should go: a new sample in which fewer than half of the episodes are confirmed or fewer than two thirds of the crossings are preceded.
This note tests that on readings from 2023, 2024 and 2025.

**Result.**
Across 43 gauges in four basins, 1,167 of 1,625 episodes were confirmed (71.8%) and 917 of 1,164 crossings were preceded (78.8%).
Neither limit is crossed, so by its own criterion the projection stays.
An earlier trial on three yearly series from two gauges confirmed only 49 of 114 episodes (43%). That is under one half, so on its own the trial would have met the removal criterion.
The pooled figures hide weak spots. In the Pomba basin 65.3% of the crossings were preceded, just under two thirds, and at three gauges fewer than half of the episodes were confirmed.

## Protocol

This section was committed before any gauge of the main sample was scored.
Two of its series had been downloaded by then, Itaperuna in 2023 to see how the service answers and Passo Carreiro in 2024 during the trial below. Neither was scored.
A later change to it is listed under "Changes to the protocol".

**What was already known.**
A trial scored three yearly series before this protocol existed: Muçum in 2024 and 2025 and Linha José Júlio in 2025.
It confirmed 49 of 114 episodes (43%) and preceded 29 of 43 crossings (67%).
Because of that, those two gauges are kept out of the main sample and reported apart.

**Gauges.**
The candidates are all the gauges in the bundled allowlist that meet these three conditions.

* SACE lists them under Guaíba, Taquari, Caí, Uruguai, Muriaé or Pomba. These are the four basins that hold 78 of the 84 crossings in the first study; Taquari and Caí are part of Guaíba.
* Their SACE report showed at least one official threshold on 2026-12-30.
* The station name on SACE carries an ANA code that exists in ANA's list of telemetric stations.

That gives 71 gauges, listed with their thresholds in [river-rise-gauges.csv](river-rise-gauges.csv).
None was picked or dropped for its score.
A candidate enters the main sample when both of these hold.

* At least 75% of the hours in each of the three years have a level reading.
* In December 2026, at least 95% of the readings that ANA and SACE share are within 1 cm. This shows that both are the same sensor.

The test needs at least five such gauges in at least two basins. Otherwise there is no result.

**Readings.**
They come from ANA's [telemetry service](http://telemetriaws1.ana.gov.br/ServiceANA.asmx), 1 January 2023 to 31 December 2025.
Stamps are read as UTC−3, as the app does. Brazil had no daylight saving time in these years.
Blank levels are left out. Nothing else is removed, because the app would have used the same readings.

**Rule and scores.**
Both are the functions in [river_rise.py](../scripts/river_rise.py), unchanged: a six-hour window, a six-hour horizon, the last-hour conditions and a reader who sees each reading one hour late.
The three years of a gauge are one series.
An event belongs to the year in which it starts.

**Verdict.**
It uses the pooled counts of the main sample against the two limits quoted above, one half and two thirds.
The interval does not change the verdict. It says how firm the verdict is.

**Interval.**
Crossings from one storm are not independent.
Within a region, South (Guaíba and Uruguai) or Southeast (Muriaé and Pomba), events are one storm while no more than 48 hours pass between the end of one and the start of the next, at any gauge.
The 95% interval resamples whole storms 10,000 times and takes the 2.5% and 97.5% points.
Below ten storms no interval is given.
The range of the shares when one gauge is left out is also reported.

**Cuts.**
Threshold (attention, alert, flood), year, basin and gauge.

**Checks that cannot change the verdict.**

* Sensor steps: leave out events with a change of more than 100 cm between two readings within 24 hours of them.
* Sensor drift and datum changes: ANA also publishes what an observer read on the staff gauge at 07:00 and 17:00. Keep only the events in months where the median difference from the telemetry is at most 10 cm, from ten or more readings.
* Time zone: find the shift, from −3 to +3 hours, at which telemetry and staff gauge agree best.
* Today's thresholds on past years: move every threshold 50 cm down and 50 cm up.
* Sample: add the two gauges from the trial, and separately use every candidate whatever its coverage.
* Windows of three and twelve hours, for the third criterion in RIVER_RISE.md.

**Upstream comparison.**
Each gauge is paired with the nearest main-sample gauge upstream on the same river. ANA codes on one river grow downstream.
On 2023, least squares without an intercept fits the rise over the next 1 to 6 hours to two numbers: the six-hour change at the gauge and the six-hour change upstream.
It uses the hourly evaluations where the app would show both changes and at least one is 10 cm or more.
In 2024 and 2025 a projection is shown when the fitted level reaches the next threshold within six hours, and it is scored in the same way as the rule.
The same fit without the upstream change shows how much of any difference comes from fitting alone.

## Changes to the protocol

One check was changed and one was added after the first run. Neither touches the main sample or the verdict.

* **Staff-gauge comparison.** ANA's telemetry seems to carry observer entries of its own. Of the 358 readings that differ between ANA and SACE in December 2026, 351 are at 07:00 or 17:00. The staff gauge is therefore compared with the readings 15 and 30 minutes either side, not with the one at the same minute.
* **One more check.** The whole study is repeated without the 07:00 and 17:00 readings, because the app reads SACE and would probably not have seen those entries.

**A correction to the main sample.**
The first results left out the Iraí gauge (74100000), against the protocol.
The script skipped any gauge with fewer than 50 December readings in either source, and the protocol sets no such minimum.
Iraí meets both written conditions: 41 of its 43 shared readings (95.3%) are within 1 cm, and each year has readings in at least 98% of the hours.
The minimum was in the script before any gauge of the main sample was scored. A review found the mistake after the results were known.
Iraí scores below the average, so both shares fall. The verdict is the same.

| Main sample | Episodes confirmed (95% interval) | Crossings preceded (95% interval) |
| --- | --- | --- |
| Before, 42 gauges without Iraí | 1105 of 1520 (72.7%, 68%-77%) | 878 of 1108 (79.2%, 76%-82%) |
| After, 43 gauges | 1167 of 1625 (71.8%, 67%-76%) | 917 of 1164 (78.8%, 76%-82%) |
| Iraí alone | 62 of 105 (59.0%, 47%-69%) | 39 of 56 (69.6%, 56%-82%) |

The same minimum had skipped Rio Pardo. All 45 of its shared readings are equal, but it stays out because it has readings in only 47% to 73% of the hours of each year.

**Details that the protocol leaves out.**

* The protocol says that Itaperuna had been downloaded for 2023. The first three months of 2024 had been too, also without scoring them.
* For Encruzilhada II and Feliz, the code on SACE is not in ANA's list. They were matched by name and position, less than 100 m apart. Encruzilhada II is in the main sample.
* At 11 gauges of the main sample, ANA gives two different levels for some 07:00 and 17:00 stamps, 14,549 in all. The last one in the reply is used. Taking the first, the lowest or the highest instead raises the episodes by at most 0.2 points and the crossings by at most 1.2.

## The path is the same

* [river_rise_ana.py](../scripts/river_rise_ana.py) calls the crossing, projection and scoring functions of river_rise.py. That file now returns each episode and crossing instead of only their totals. On a download of 2026-12-30 its `study` command prints the same bytes before and after.
* The three yearly series of the trial give 49 of 114 and 29 of 43 again. The trial had used a separate program written from the text of RIVER_RISE.md. That program also gives the same six totals as river_rise.py at each of the 43 gauges here.
* ANA and SACE share 137,311 readings between 30 November and 30 December 2026, and 99.74% are equal. Over those days each source gives 250 displays, 45 confirmed episodes and 50 of 55 crossings preceded. ANA gives 71 episodes and SACE 69.
* A rise worked out by hand is in [test_river_rise_ana.py](../scripts/test_river_rise_ana.py).

## Sample

Of the 71 candidates, 44 pass both conditions. Muçum is one of them and is kept apart.
That leaves 43 gauges with 4,249,259 readings: 18 of the gauges are in the Uruguai basin, 13 in Guaíba, 6 in Pomba and 6 in Muriaé.
Itaqui has enough readings but does not match SACE: 50 of its 58 shared readings (86%) are within 1 cm.
The other 26 lack readings. 17 of them are in Guaíba, Linha José Júlio among them, and six of those have no reading at all in 2023.
A gauge that a flood took out can be missing for that reason, so one of the checks below uses every candidate.

The 1,164 crossings fell on 323 days, 85 of them on the four busiest.
Another 160 candidate crossings are not counted: 101 fell back within the hour, 53 came after a gap of more than three hours and 6 had no reading in the hour that followed.
Of the 53 after a gap, 19 then stayed above the threshold.

## Results

The first row is the verdict. RIVER_RISE.md had 80 of 124 episodes (65%), 63 of 84 crossings (75%) and a median lead of 3.0 hours.

| Cut | Episodes confirmed (95% interval) | Of those, late | Crossings preceded (95% interval) | Median lead (quartiles) | Storms |
| --- | --- | --- | --- | --- | --- |
| **All** | 1167 of 1625 (71.8%, 67%-76%) | 84 | 917 of 1164 (78.8%, 76%-82%) | 3.0 h (1.5-5.0) | 133 |
| Attention | 650 of 912 (71.3%, 66%-75%) | 58 | 495 of 647 (76.5%, 72%-81%) | 2.8 h (1.2-4.8) | 132 |
| Alert | 331 of 476 (69.5%, 62%-75%) | 21 | 257 of 323 (79.6%, 75%-84%) | 3.0 h (1.5-5.2) | 73 |
| Flood | 186 of 237 (78.5%, 69%-85%) | 5 | 165 of 194 (85.1%, 80%-89%) | 4.2 h (2.2-5.5) | 36 |
| 2023 | 527 of 700 (75.3%, 66%-81%) | 39 | 418 of 530 (78.9%, 73%-84%) | 3.0 h (1.5-5.0) | 35 |
| 2024 | 343 of 509 (67.4%, 59%-73%) | 24 | 265 of 343 (77.3%, 73%-82%) | 3.2 h (1.5-5.0) | 59 |
| 2025 | 297 of 416 (71.4%, 64%-76%) | 21 | 234 of 291 (80.4%, 74%-85%) | 3.0 h (1.8-5.2) | 41 |
| Guaíba | 479 of 630 (76.0%, 70%-80%) | 27 | 407 of 509 (80.0%, 76%-84%) | 3.0 h (1.5-5.2) | 68 |
| Muriaé | 112 of 179 (62.6%, 51%-71%) | 7 | 84 of 111 (75.7%, 65%-85%) | 2.6 h (1.0-4.5) | 26 |
| Pomba | 196 of 328 (59.8%, 49%-68%) | 32 | 111 of 170 (65.3%, 62%-69%) | 1.8 h (0.8-3.0) | 43 |
| Uruguai | 380 of 488 (77.9%, 73%-81%) | 18 | 315 of 374 (84.2%, 79%-89%) | 4.0 h (2.2-5.5) | 47 |

The share of projections reached by the stated time was 27%, and 66% were reached within twice that time. The level had not arrived within 48 hours for 21% of them.

**No single gauge decides it.**
Leaving out one gauge at a time moves the episodes between 71.0% and 72.7% and the crossings between 78.0% and 79.7%.

**It varies by gauge.**
Among gauges with at least ten events, 3 of 40 are under one half for episodes and 10 of 36 are under two thirds for crossings.
All 43 are in [river-rise-replication.csv](river-rise-replication.csv), by year and threshold.

| Gauge | Basin | Episodes confirmed | Crossings preceded |
| --- | --- | --- | --- |
| Guarani | Pomba | 61 of 91 (67%) | 33 of 51 (65%) |
| Astolfo Dutra | Pomba | 30 of 53 (57%) | 14 of 22 (64%) |
| Usina Maurício - Jusante | Pomba | 40 of 73 (55%) | 26 of 40 (65%) |
| Santo Antônio de Pádua II | Pomba | 26 of 42 (62%) | 10 of 18 (56%) |
| Aperibé | Pomba | 22 of 44 (50%) | 13 of 23 (57%) |
| Carangola | Muriaé | 15 of 32 (47%) | 7 of 15 (47%) |
| Encruzilhada II | Uruguai | 24 of 24 (100%) | 21 of 32 (66%) |
| Linha Jatai | Uruguai | 1 of 12 (8%) | 1 of 1 (100%) |
| Rosário do Sul | Uruguai | 13 of 13 (100%) | 7 of 11 (64%) |
| São Vendelino | Guaíba | 17 of 42 (40%) | 5 of 19 (26%) |
| São Leopoldo | Guaíba | 21 of 24 (88%) | 17 of 34 (50%) |

**The low share of the trial holds at its two gauges.**
Over the three years both confirm far fewer episodes than the main sample, and precede about as many crossings. They are on the same river system, one upstream of the other.

| Gauge | Basin | Episodes confirmed | Crossings preceded |
| --- | --- | --- | --- |
| Linha José Júlio | Guaíba | 34 of 78 (44%) | 25 of 33 (76%) |
| Muçum | Guaíba | 60 of 109 (55%) | 43 of 52 (83%) |

## Checks

| Sample | Episodes confirmed (95% interval) | Of those, late | Crossings preceded (95% interval) | Median lead (quartiles) | Storms |
| --- | --- | --- | --- | --- | --- |
| Without events near a step over 100 cm | 1148 of 1600 (71.8%, 67%-76%) | 82 | 909 of 1149 (79.1%, 76%-82%) | 3.0 h (1.5-5.0) | 132 |
| Only months where the staff gauge agrees within 10 cm | 1099 of 1525 (72.1%, 67%-76%) | 77 | 867 of 1090 (79.5%, 76%-82%) | 3.2 h (1.5-5.2) | 130 |
| Every threshold -50 cm | 1472 of 2113 (69.7%, 65%-74%) | 139 | 1108 of 1588 (69.8%, 65%-73%) | 3.0 h (1.5-5.0) | 173 |
| Every threshold +50 cm | 866 of 1170 (74.0%, 69%-78%) | 43 | 702 of 853 (82.3%, 79%-86%) | 3.5 h (1.8-5.2) | 110 |
| With Muçum and Linha José Júlio | 1261 of 1812 (69.6%, 64%-74%) | 96 | 985 of 1249 (78.9%, 76%-82%) | 3.0 h (1.5-5.0) | 131 |
| Linha José Júlio alone | 34 of 78 (43.6%, 31%-58%) | 3 | 25 of 33 (75.8%, 61%-90%) | 1.2 h (0.8-2.8) | 42 |
| Muçum alone | 60 of 109 (55.0%, 43%-67%) | 9 | 43 of 52 (82.7%, 73%-92%) | 1.8 h (1.0-2.2) | 56 |
| Every candidate, whatever its coverage | 1747 of 2485 (70.3%, 65%-74%) | 134 | 1366 of 1736 (78.7%, 76%-81%) | 3.0 h (1.5-5.0) | 132 |
| Without the 07:00 and 17:00 readings | 1180 of 1636 (72.1%, 67%-76%) | 82 | 947 of 1180 (80.3%, 77%-83%) | 3.0 h (1.5-5.0) | 133 |

* **Thresholds.** Today's thresholds were applied to past years. No dated record of older ones was found, so a real change is not tested. With every threshold 50 cm lower the crossings fall to 69.8%, and the interval then includes two thirds.
* **Datum and drift.** The staff gauge could be compared at all 43 gauges, in 1,513 gauge-months. The median offset was over 10 cm in 47 of them. If the staff gauge itself was moved, both records move together and this does not see it.
* **Time zone.** Telemetry and staff gauge agree best with no shift at 33 gauges, one hour at 9 and two hours at 1. None points to the three hours that UTC stamps would give. The rule uses differences in time, so a constant shift changes only the day and year an event is counted in.
* **Windows.** With the same six-hour horizon, three hours precedes 857 of the 1,164 crossings and twelve hours 839, against 917 for six. The third criterion in RIVER_RISE.md is not met either.

## Upstream comparison

There are 22 pairs of neighbours on a river. Scores are for 2024 and 2025 at the downstream gauges.

| Projection | Episodes confirmed (95% interval) | Of those, late | Crossings preceded (95% interval) | Median lead (quartiles) | Storms |
| --- | --- | --- | --- | --- | --- |
| Frozen rule | 310 of 421 (73.6%, 67%-79%) | 12 | 260 of 313 (83.1%, 78%-88%) | 3.5 h (2.0-5.2) | 70 |
| Fitted on 2023, own and upstream change | 297 of 331 (89.7%, 86%-93%) | 19 | 241 of 313 (77.0%, 70%-83%) | 3.0 h (1.5-4.5) | 65 |
| Fitted on 2023, own change only | 275 of 314 (87.6%, 83%-91%) | 35 | 213 of 313 (68.1%, 59%-75%) | 2.8 h (1.2-4.5) | 67 |

The fit with the upstream gauge raises 34 episodes that are not confirmed, against 111 for the straight line, and precedes 19 fewer crossings.
Most of the drop in unconfirmed episodes comes from fitting each gauge to its own past: the fit without the upstream gauge raises 39.
The upstream gauge adds 28 crossings to that fit.
This is one simple model on pairs chosen by station code. It does not use travel time or rain.

## What the criteria say

* **Removing the projection:** not met. Both pooled shares are above their limits, and so are the lower ends of both intervals.
* **An email trigger:** not met. It asks for four of five episodes confirmed and a median lead above three hours. The main sample has 71.8% and 3.0 hours.
* **Another window:** not met.

The criterion speaks of a sample, not of a basin or a gauge. Read for Pomba alone, the crossings (111 of 170, 65.3%) would meet it.
Whether to hide the projection at gauges like those in the table is a separate decision, and choosing them from this table would need another new sample to test it.

## Limits

* These are archived readings. One that reached ANA late, or was corrected later, counts here as if it had been on time. The match with SACE covers 31 days of 2026 only.
* The reader's one-hour delay is still an assumption.
* The interval treats storms as independent and allows for nothing else. South and Southeast are split, and storms more than 48 hours apart count as separate even in one wet month.
* Large storms weigh most. The 57 storms with one to three episodes confirm 28 of 94, and the seven largest confirm 433 of 541.
* The 237 flood-stage episodes and 194 flood-stage crossings come from 36 storms. The years include the flood of May 2024 in the South, but several gauges in the Taquari and Caí valleys have few readings that year.
* Basins outside the four named here are not tested.

## Reproduce

```sh
python3 scripts/river_rise.py fetch ../sace-series
python3 scripts/river_rise_ana.py fetch ../ana-series
python3 scripts/river_rise_ana.py check ../ana-series ../sace-series
python3 scripts/river_rise_ana.py study ../ana-series
```

The second command makes 355 requests one at a time with a three-second pause, took 28 minutes and writes 74 MB outside the repository.
It skips files already saved and stops after five failures in a row, so it can be run again.
The third needs the first, and SACE no longer serves the days it was run on.
The fourth takes about two minutes of processor time and writes the results file.
The rerun of the trial, the comparison with its separate program, the other choices for repeated stamps and the counts by storm size are not part of the script.
