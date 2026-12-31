"""Reduce the readings of the Muçum gauge to the climb of the May 2024 flood.

Usage: python3 scripts/mucum_levels.py [saved reply.xml]

Without a file the script asks ANA for the days in QUERY. It writes one level
in cm for every 15 minutes, from the lowest reading before the flood to the
highest, in the local time of the gauge (UTC-3). A reading that ANA did not
publish is null. It needs only the Python standard library.
"""

import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from pathlib import Path

QUERY = (
    "http://telemetriaws1.ana.gov.br/ServiceANA.asmx/DadosHidrometeorologicos"
    "?codEstacao=86510000&dataInicio=28/04/2024&dataFim=02/05/2024"
)
OUT = Path(__file__).resolve().parent / "search" / "mucum-levels.json"
STEP = timedelta(minutes=15)


def reduce(text):
    levels = {}
    for row in ET.fromstring(text).iter("DadosHidrometereologicos"):
        when = datetime.fromisoformat(row.findtext("DataHora").strip())
        level = (row.findtext("Nivel") or "").strip()
        if when in levels or when.minute % 15 or when.second:
            raise ValueError(f"Unexpected reading at {when}")
        levels[when] = round(float(level)) if level else None
    read = [when for when, cm in levels.items() if cm is not None]
    if not read:
        raise ValueError("No readings in the reply")
    # The first of equal readings.
    top = min(read, key=lambda when: (-levels[when], when))
    low = min((when for when in read if when <= top), key=lambda when: (levels[when], when))
    return {
        "start": low.isoformat(timespec="minutes"),
        "minutes": 15,
        "cm": [levels.get(low + STEP * i) for i in range((top - low) // STEP + 1)],
    }


if __name__ == "__main__":
    if len(sys.argv) > 1:
        reply = Path(sys.argv[1]).read_text(encoding="utf-8")
    else:
        with urllib.request.urlopen(QUERY, timeout=120) as response:
            reply = response.read().decode("utf-8")
    series = reduce(reply)
    OUT.write_text(json.dumps(series, separators=(",", ":")) + "\n", encoding="utf-8")
    print(series["start"], len(series["cm"]), "readings,", series["cm"].count(None), "missing")
