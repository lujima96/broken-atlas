def reading_response(beacon, charge):
    if charge is None:
        return [404, {"error": "reading not found"}]
    return [200, {"beacon": beacon, "charge": charge}]
