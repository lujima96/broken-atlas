import csv
import re
from datetime import datetime, timezone

EVENT_FIELDS = ("event_id", "beacon", "observed_at", "charge")
CUTOFF_FIELDS = ("beacon", "cutoff")
TIMESTAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(Z|[+-][0-9]{2}:[0-9]{2})")
CHARGE = re.compile(r"[0-9]+")


def utc_timestamp(value):
    text = value.strip()
    if not TIMESTAMP.fullmatch(text):
        raise ValueError("expected an ISO timestamp with seconds and an offset")
    # Reject offsets with invalid minute fields before parsing and normalizing.
    if not text.endswith("Z") and int(text[-2:]) >= 60:
        raise ValueError("invalid offset")
    converted = datetime.fromisoformat(text).astimezone(timezone.utc)
    if not 2000 <= converted.year <= 2099:
        raise ValueError("UTC year must be between 2000 and 2099")
    return converted.isoformat(timespec="seconds").replace("+00:00", "Z")


def table(source, fields):
    reader = csv.DictReader(source, strict=True)
    if reader.fieldnames != list(fields):
        raise ValueError(f"expected header {','.join(fields)}")
    return reader


def event_values(row):
    if None in row or any(value is None for value in row.values()):
        return None, "invalid_row"
    event_id, beacon = row["event_id"].strip(), row["beacon"].strip()
    if not event_id or not beacon:
        return None, "missing_identity"
    try:
        observed = utc_timestamp(row["observed_at"])
    except (ValueError, OverflowError):
        return None, "invalid_timestamp"
    charge = row["charge"].strip()
    if not charge:
        return None, "missing_charge"
    if not CHARGE.fullmatch(charge):
        return None, "invalid_charge"
    # Remove leading zeroes before checking length, so huge invalid numerals never reach int().
    digits = charge.lstrip("0") or "0"
    if len(digits) > 4 or int(digits) > 1000:
        return None, "invalid_charge"
    return {"event_id": event_id, "beacon": beacon, "observed_at": observed, "charge": int(digits)}, None


def clean_events(source):
    accepted, rejected, seen = [], [], set()
    for number, record in enumerate(table(source, EVENT_FIELDS), start=2):
        event, reason = event_values(record)
        event_id = (record.get("event_id") or "").strip()
        if reason is None and event_id in seen:
            reason = "duplicate_id"
        if reason is None:
            seen.add(event_id)
            accepted.append(event)
        else:
            rejected.append({"row": number, "event_id": event_id, "reason": reason})
    accepted.sort(key=lambda item: (item["observed_at"], item["beacon"], item["event_id"]))
    return accepted, rejected


def read_cutoffs(source):
    cutoffs, seen = [], set()
    for number, row in enumerate(table(source, CUTOFF_FIELDS), start=2):
        if None in row or not (row.get("beacon") or "").strip():
            raise ValueError(f"invalid cutoff at row {number}")
        beacon = row["beacon"].strip()
        try:
            cutoff = utc_timestamp(row.get("cutoff") or "")
        except (ValueError, OverflowError) as error:
            raise ValueError(f"invalid cutoff at row {number}") from error
        key = (cutoff, beacon)
        if key in seen:
            raise ValueError(f"duplicate cutoff at row {number}")
        seen.add(key)
        cutoffs.append({"beacon": beacon, "cutoff": cutoff})
    return sorted(cutoffs, key=lambda item: (item["cutoff"], item["beacon"]))
