def ready_lamps(records):
    names = []
    for lamp in records:
        if lamp.get("charge", 0) >= 3 and not lamp.get("repair", False):
            names.append(lamp["name"])
    return names
