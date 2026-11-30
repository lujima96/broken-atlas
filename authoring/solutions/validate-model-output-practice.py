def parse_reading(raw):
    import json
    try:
        obj = json.loads(raw)
    except (ValueError, TypeError):
        return None
    if not isinstance(obj, dict) or set(obj) != {"station", "charge"}:
        return None
    station, charge = obj["station"], obj["charge"]
    if not isinstance(station, str) or not 1 <= len(station.strip()) <= 40:
        return None
    if type(charge) is not int or not 0 <= charge <= 1000:
        return None
    return {"station": station.strip(), "charge": charge}
