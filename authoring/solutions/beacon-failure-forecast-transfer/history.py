import csv
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
import math

HORIZON = timedelta(hours=24)
FEATURE_FIELDS = ("beacon", "cutoff", "count", "mean_charge", "std_charge")
OUTAGE_FIELDS = ("beacon", "outage_at")


@dataclass(frozen=True)
class Example:
    beacon: str
    cutoff: datetime
    charge: float | None
    outage: bool = False


def utc_time(text):
    value = datetime.fromisoformat(text)
    if not text.endswith("Z") or value.utcoffset() != timedelta(0):
        raise ValueError("expected a UTC timestamp ending in Z")
    return value


def read_table(path, fields):
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        if reader.fieldnames != list(fields):
            raise ValueError(f"expected header {','.join(fields)}")
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"malformed record in {path.name}")
            yield row


def load_features(path):
    examples, seen = [], set()
    for row in read_table(path, FEATURE_FIELDS):
        beacon = row["beacon"].strip()
        cutoff = utc_time(row["cutoff"])
        count = int(row["count"])
        charge = float(row["mean_charge"]) if row["mean_charge"] else None
        if not beacon or count < 0 or ((count == 0) != (charge is None)):
            raise ValueError("inconsistent feature row")
        if charge is not None and (not math.isfinite(charge) or not 0 <= charge <= 1000):
            raise ValueError("invalid mean charge")
        key = (beacon, cutoff)
        if key in seen:
            raise ValueError("duplicate feature row")
        seen.add(key)
        examples.append(Example(beacon, cutoff, charge))
    return sorted(examples, key=lambda row: (row.cutoff, row.beacon))


def load_outages(path):
    by_beacon = {}
    for row in read_table(path, OUTAGE_FIELDS):
        beacon = row["beacon"].strip()
        if not beacon:
            raise ValueError("missing beacon in outage log")
        by_beacon.setdefault(beacon, []).append(utc_time(row["outage_at"]))
    return by_beacon


def label_rows(features, outages):
    result = []
    for row in features:
        events = outages.get(row.beacon, ())
        outage = any(row.cutoff <= at < row.cutoff + HORIZON for at in events)
        result.append(replace(row, outage=outage))
    return result


def split_rows(rows, validation_start, test_start, observed_through):
    if not validation_start < test_start < observed_through:
        raise ValueError("require validation start < test start < observed through")
    splits = {name: [] for name in ("train", "validation", "test", "gap", "incomplete")}
    for row in rows:
        end = row.cutoff + HORIZON
        if end > observed_through:
            split = "incomplete"
        elif row.cutoff < validation_start:
            split = "train" if end <= validation_start else "gap"
        elif row.cutoff < test_start:
            split = "validation" if end <= test_start else "gap"
        else:
            split = "test"
        splits[split].append(row)
    return splits
