def known_readings(readings, stations):
    return [{"station":r["station"],"charge":r["charge"]} for r in readings if r.get("station") in stations and type(r.get("charge")) is int and 0 <= r["charge"] <= 1000]
