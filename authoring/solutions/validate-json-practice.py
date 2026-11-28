def normalize_reading(payload):
    if not isinstance(payload, dict):
        return None
    beacon = payload.get("beacon")
    charge = payload.get("charge")
    if not isinstance(beacon, str) or not beacon.strip():
        return None
    if type(charge) is not int or charge < 0:
        return None
    return {"beacon": beacon.strip(), "charge": charge}
