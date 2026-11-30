def validate_reading(value, maximum):
    if not isinstance(value, dict) or set(value) != {"station", "charge"}:
        return None
    station, charge = value["station"], value["charge"]
    if not isinstance(station, str) or not 1 <= len(station.strip()) <= 40:
        return None
    if type(charge) is not int or not 0 <= charge <= maximum:
        return None
    return {"station": station.strip(), "charge": charge}


def write_decision(previous, payload):
    if previous is None:
        return "created"
    return "replay" if previous == payload else "conflict"
