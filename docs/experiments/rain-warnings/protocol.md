# Protocol: did the INMET warning come before, during or after the disaster?

This file was written before any rain value was read for any town in the list, and without opening the archive of warnings.
The time it was saved and its SHA-256 are in `protocol.sha256`.
The time comes from the clock of the computer that wrote it. No outside party has certified it.
This file is not edited after that. Any change goes to `deviations.md`, with the time, the reason and what had already been seen.

## 1. Question

For the rain disasters with most deaths in Brazil from August 2021 to December 2025, was the public INMET rain warning for that town sent before, during or after the disaster?

The study is about the order of two times.
It cannot say whether a warning reached anyone, what people were told, or what any person should have done.
It says nothing about CEMADEN, state or municipal alerts.

## 2. Order of work

1. `events.csv` is made from the official file.
2. This protocol is saved and its SHA-256 recorded, together with the SHA-256 of `events.csv`.
3. The rain range of each row is computed and saved in `sealed/rain.csv`, with its SHA-256.
4. Two readers look for the documented hour, each alone. Each saves a file and its SHA-256 before seeing the other's.
5. The two readings are joined by the rule in section 6.
6. Only then is `sealed/` opened and the test in section 8 is done.
7. Only then is the archive of warnings opened, and only if section 9 allows it.

Readers get this file and `events.csv`.
They must not open `sealed/`, `downloads/`, `scripts/`, the archive of warnings, discussion 19 of the organization, or each other's work.
If a source they read states the time of a warning or of rain, they do not copy it, and they note in the row that they saw it.

## 3. What the preparer had already seen

- Discussion 19 (https://github.com/orgs/Tokens4Humanity/discussions/19), which is part of the task. It states warning times for R01, R02, R04 and R08, and shares for all disasters together.
- The official descriptions in `events.csv`. Two of them name a part of the day: R27, and another field of the record of R01.
- Titles of papers, used for the kind of process. Two titles give the days of the rain (R03 and the event of R02).
- The preparer is an AI model. It may have read about the best known cases in training. This cannot be measured.
- No news was searched and no paper was opened.

For these reasons every rule below is general. None is written for one row.

## 4. The list

Source: Atlas Digital de Desastres no Brasil, Ministry of Integration and Regional Development.
File: https://atlasdigital.mdr.gov.br/arquivos/2026/BD_Atlas_1991_2025_v1.1_2026.08.06_Consolidado.csv
SHA-256 of the file read on 30 December 2026: `78f7efd2d853021678ff4af891e938375b9fd0ce77026cbe052a53dae12bf425`.
Script: `scripts/build_events.py`.

- **Kinds kept:** `Chuvas Intensas`, `Inundações`, `Enxurradas`, `Movimento de Massa` and `Alagamentos`, as in discussion 19.
- **Period:** event date from 1 August 2021 to 31 December 2025. There are 282 records with deaths and 1,037 deaths.
- **Ties:** the 25th to the 34th place all have 5 deaths. Any cut at 30 would be arbitrary, so all are kept. The list has **34 rows and 667 deaths**.
- **Duplicates:** two records of the same town with dates at most 3 days apart are one row. The record with most deaths stays, deaths are not added, and the other number goes to `merged_records`. This joined one pair in the 282 records (Ouro Preto, 10 January 2022). No row of the list had a duplicate.
- **Same event:** rows whose town seats are at most 250 km apart and whose dates are at most 5 days apart, in a chain, share an `event_id`. This gives 18 events. Twelve rows are the rain of April and May 2024 in Rio Grande do Sul.
- **Deaths** are the number in the record. It is what the town filed and can differ from later official counts. The rows also list 33 missing people.
- **Dates** can be wrong. In 7 rows the event date equals the filing date, so it may be the day of the report. In others the rain lasted many days and the record has only one date.
- **Text cut:** the record of R27 quotes news articles that name victims. That part was removed and replaced by one sentence.

### Kind of process

| `process` | Rows | Meaning |
| --- | --- | --- |
| `landslide_or_flash_flood` | 24, from 15 events | The water or the earth moves within hours of the rain. This is the main group. |
| `river_flood` | 7, from 2 events | A large river brings water from far away, hours or days after the rain. |
| `seasonal_river_flood` | 2 | The Amazon or the Solimões stays high for weeks. |
| `rock_fall` | 1 | A block of rock fell. The record does not mention rain. |

`process_basis` says where this comes from: `atlas` (the record says it), `paper` (the title of a paper says it) or `place` (inferred here from the town and the size of its rivers, and possibly wrong).
There are 10 rows with `place`.
River size is the largest drained area within 3 km of the town seat in HydroRIVERS 1.0 (https://www.hydrosheds.org/products/hydrorivers).

A reader who finds a source for what killed people writes it down.
If it contradicts `process`, the row changes group before `sealed/` is opened, and both groupings are reported.

## 5. The hour of the disaster

**The fatal event** of a row is the single landslide, flash flood or flood wave that killed the most people in that town in that spell of rain.
If the sources do not separate the deaths, it is all the fatal events inside the 24 hours with most deaths.

**The documented range** goes from the earliest to the latest clock time at which the sources allow the fatal event to have happened.
With several events that cannot be separated, it goes from the first to the last.

These are not the hour of the disaster: the start of the rain, the peak of the rain, a siren, a warning, a decree, the arrival of a rescue team, the finding of a body, the publication of a news item.
A call to the fire brigade, a rescue or a photo only gives the latest time. The earliest time then needs its own source.
If no source gives an earliest time, the range has no start and the row has no documented hour.

If it is known, the reader also records the range of the **first fatal event** in the town.

### Sources, in this order

1. Official reports: disaster forms, technical reports of SGB, CEMADEN, CENAD, public prosecutors, courts, accident reports.
2. Statements of the fire brigade and of Civil Defense, on their own pages or quoted by name in the news.
3. Scientific papers.
4. News published up to 3 days after the event.

Later news, encyclopedias and social networks do not count. They may be used only to find one of the four.
The highest source that gives an hour sets the range.
A lower source can narrow it, but cannot move it outside.
If two sources of the same level do not overlap, the range covers both and the reader notes it.

### From words to hours

| Words in the source | Range |
| --- | --- |
| "às 18h20" | 18:00 to 19:00, the whole clock hour |
| "por volta das 18h", "cerca de 18h" | 17:00 to 19:00 |
| "madrugada" / "manhã" / "tarde" / "noite" | 00:00-06:00 / 06:00-12:00 / 12:00-18:00 / 18:00-24:00 |
| "início da" or "começo da" + period | first 3 hours of the period |
| "fim da" or "final da" + period | last 3 hours of the period |
| "noite de sábado para domingo" | 18:00 to 06:00 |
| only a day | 24 hours, so no documented hour |

Times are written in Brasília time (UTC-3 in the whole period, without daylight saving time).
Local time in Amazonas (R17 and R24) is UTC-4, so one hour is added.

### What a reader records, for each row

- `row_id`, reader, date and time of the search, words searched.
- Whether the date of the Atlas is right, and the date found.
- Start and end of the range, in Brasília time, for the fatal event and, if known, for the first fatal event.
- For the start and for the end: the kind of evidence (stated hour, words, call, witness, camera).
- Number of deaths in that event, and what killed people.
- For each source: address, publisher, level 1 to 4, date of publication, an archived address if there is one, and a quote of at most 25 words in the original language.
- No name of a victim, in the quote or anywhere else.
- "No hour found" is a result. The reader records where they looked. Nothing is estimated.

## 6. Joining the two readers

- If the two ranges overlap, or are at most 1 hour apart, the row's range goes from the earliest start to the latest end.
- If they are more than 1 hour apart, the higher source level wins. At the same level the row has no documented hour.
- If only one reader found an hour, the other checks that source alone, and accepts or refuses it. A refusal means no documented hour.
- **A row has a documented hour only if the joined range is at most 12 hours wide.** This holds for every class, so that a wide range cannot count only when it helps one side.
- If the readers are more than 1 hour apart in more than one third of the rows where both found an hour, the reading is not reliable and no before or after result is published.

## 7. The rain range

Source: MERGE hourly, CPTEC/INPE, https://ftp.cptec.inpe.br/modelos/tempo/MERGE/GPM/HOURLY/.
It joins satellite estimates (GPM IMERG) with rain gauges, in boxes of 0.1 degree, about 11 km wide, one file per hour in UTC.

The same rule is used for all rows:

1. **Window:** 96 hours, from 00:00 (Brasília) two days before the Atlas date to 24:00 of the day after it.
2. **Boxes:** those with the center inside the border of the municipality (IBGE), and the box of the town seat (IBGE, 2010). Boxes with the center more than 50 km from the seat are left out.
3. **Wettest place and day:** for each box, the 24 consecutive hours with most rain in the window. The box with the highest total is used. In a tie, the box nearest to the seat, then the earliest hours.
4. **Rain range:** inside those 24 hours, the shortest run of consecutive hours with at least half of the rain. In a tie, the run with more rain, then the earliest.
5. **Status:**
   - `missing`: any of the 24 hours is missing, or more than 3 of the 96. No range.
   - `weak`: less than 20 mm in the 24 hours. MERGE did not see the storm. No range.
   - `spread`: the range is wider than 12 hours. It is written but not used.
   - `usable`: all others.

For `river_flood`, `seasonal_river_flood` and `rock_fall` the range is written only as a description.
**It is never used to place them in time**, because the water or the rock comes hours, days or weeks after the rain, or without it.

Two other versions are computed and saved, and never replace the main one: the mean of all boxes in place of the wettest box, and a window of 72 hours that starts one day before the Atlas date.
The number of rows whose range moves by more than 6 hours is reported.

If an automatic INMET station lies in the municipality or up to 15 km from the seat, and has at least 90 of the 96 hours, the same steps 3 to 5 are applied to it and written beside the row.
This is a check. It does not replace the MERGE range.

### Test of the reading, before any row is computed

The documents of MERGE do not say if the hour in the file name is the start or the end of the hour of rain.
This is measured, with stations more than 100 km from every town in the list, in the hours that the study needs:

- Rain at INMET automatic stations, whose reading at a given hour covers the hour before it, against the MERGE box that holds the station, with the files shifted from -3 to +3 hours.
- Weather reported by airports (NOAA Integrated Surface Database), as a second check that does not come from INMET gauges.

The reading passes if one shift is the best in every year used and if the median correlation of the stations at that shift is at least 0.5.
If it does not pass, no rain range is computed.

The INMET hourly files come from an open copy, doi:10.5281/zenodo.24091186, because the INMET site refused the connection on 30 December 2026.
If that copy cannot be read for some year, the test uses the years it has and says so.

## 8. May the rain be used to place a disaster in time?

The rows compared are those of the main group with both a documented hour and a `usable` rain range.
The gap is zero if the two ranges overlap. If not, it is the time between the end of one and the start of the other.
Two ranges **agree** if the gap is at most 6 hours.
If the documented hour falls outside the 96 hours, because the Atlas date is far off, the row stays in the comparison with the gap it has. The rain rule knows only that date, so this is one of its errors.

**The rain may be used only if all four are true:**

1. There are at least 10 rows to compare, from at least 6 events.
2. They agree in more than half of the rows.
3. They agree in more than half of the events, with one row per event, the one with most deaths.
4. The agreement is better than luck. For each row, the rain range is moved to every possible hour of the 96, and the share of places where it would agree is its chance by luck. The number of agreements seen must have a probability of at most 5% under those chances.

If the ranges are more than 6 hours apart in most of the rows, the rain may not be used to place a disaster in time. The same is true if any of the four fails.
This outcome is published with the table of gaps.

If all four are true, the rain can place rows of the main group that have no documented hour. The range is then widened by 6 hours on each side.
Those rows go in their own table and are never added to the documented ones.

The same count with all groups together is shown beside it, for information.

## 9. When no before or after result is published

No result is published, not even row by row, if any of these is true:

- Fewer than **12 rows** of the main group have a documented hour, or they come from fewer than **8 events**. With 12 rows, a share of one half already has a 95% interval from 25% to 75%. With fewer rows the numbers say almost nothing.
- The two readers fail the test in section 6.
- The time zone of the warnings cannot be shown (section 10).

In that case only the documented hours are published, with the reason.

## 10. Classes of warning

**Which warnings count:** INMET messages about rain: Chuvas Intensas, Acumulado de Chuva and Tempestade, of any level, that name the town by its IBGE code.
Before the join, all kinds of event in the archive are listed, and the choice for any other kind that speaks of rain is written down.

**Time sent** is when that message was published. An update counts as a new message, sent at its own time.
**In force** goes from the planned start to the planned end, or to the cancellation if it comes first.
If a warning is canceled and another one for the town is sent within 60 minutes, they count as one, with the first time sent.

Let A be the start and B the end of the documented range.

| Class | Rule |
| --- | --- |
| before | Sent before A, and in force at some time from A to B. |
| during | None of the class above. One sent from A to B was in force at some time from A to B. Its order with the disaster is not known. |
| after | None of the classes above. One was sent after B, up to 24 hours later. |
| none | None of the classes above. |

Two notes can go with `during`, `after` and `none`: `ended_before`, if a warning sent in the 72 hours before A was no longer in force at A, and `starts_later`, if one sent before A was planned to start after B.

- The result is given for any level, for orange or red, and for red alone.
- For `before`, the time from the warning to A and to B is given. Both are shown, never only the longer one.
- The class is also given for the first fatal event, where it is known, with the number of rows that change.

**Time zone:** discussion 19 reports that the time sent is in UTC with a Brasília label. The person who joins the files must show this again, with at least 20 messages whose time is known in another way. The classes are also computed with the times moved by 3 hours in each direction, and the number of rows that change is reported.

**Ordinary days:** a warning before a disaster means little if there is one on most days. For each documented row, the same rule is applied to the same town and the same hours on the days of the calendar from 15 days before to 15 days after, in the other years from August 2021 to December 2025, leaving out days up to 3 days from any record with deaths in that town. The share of ordinary days in class `before` is published beside the result, always.

## 11. Disasters that last days

- **Rain of several days** (12 rows in Rio Grande do Sul in 2024, and others): the hour is the hour of the fatal event, not of the spell of rain. If only the day is known, the row has no documented hour.
- **River floods:** they are never mixed with the main group. If the hour of the deaths is documented, the class is given in a separate table. The reader may also record when the river passed the official flood level at the gauge of the town, with its source. That is another quantity. It gets its own column and does not replace the hour of the deaths.
- **Seasonal floods** (R24 and R34): deaths are spread over weeks. No hour, no rain range and no class. They are listed as "not possible to answer".
- **Rock fall** (R12): the hour can be documented, and the class is given apart, since the record does not link it to rain.

## 12. How the result is written

- Always "x of n", with n the rows that have a documented hour, and how many of the 34 do not.
- 95% Wilson intervals, by row and by event. By event, each event counts once, by its row with most deaths.
- Large disasters are easier to document. The text says that the rows without an hour can be different.
- No sentence says that a warning would have saved anyone, or that someone failed.
- No name of a victim.
- An outcome with no result is published in the same way as any other.
