from settings import UNIQUE_STATIONS


def parse_readings(lines):
    seen = set()
    for line in lines:
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        parts = [part.strip() for part in text.split(",")]
        if len(parts) != 2:
            continue
        station, charge = parts
        if not station or not (charge.isascii() and charge.isdigit()):
            continue
        if UNIQUE_STATIONS:
            if station in seen:
                continue
            seen.add(station)
        yield {"station": station, "charge": int(charge)}


def batched(items, size):
    if size < 1:
        raise ValueError("size must be positive")
    batch = []
    for item in items:
        batch.append(item)
        if len(batch) == size:
            yield batch
            batch = []
    if batch:
        yield batch
