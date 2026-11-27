def find_station(records, minimum):
    for station in records:
        if station.get("confirmed", False) and station.get("charge", 0) >= minimum:
            return station["name"]
    return None
