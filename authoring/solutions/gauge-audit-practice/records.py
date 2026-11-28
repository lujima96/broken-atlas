import csv
from dataclasses import dataclass
from typing import TextIO


@dataclass(frozen=True)
class Reading:
    site: str
    charge: int


def parse_readings(source: TextIO) -> list[Reading]:
    reader = csv.DictReader(source, strict=True)
    if reader.fieldnames != ["site", "charge"]:
        raise ValueError("expected header site,charge")
    readings = []
    for row in reader:
        name = row["site"]
        charge = row["charge"]
        if None in row or name is None or not name.strip() or charge is None:
            continue
        try:
            parsed = int(charge)
        except ValueError:
            continue
        if parsed < 0:
            continue
        readings.append(Reading(name.strip(), parsed))
    return readings


def keep_readings(readings: list[Reading]) -> list[Reading]:
    retained: dict[str, Reading] = {}
    for reading in readings:
        retained.setdefault(reading.site, reading)
    return list(retained.values())
