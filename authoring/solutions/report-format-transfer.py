def lowest_beacon(readings):
    candidate = None
    for name in sorted(readings):
        if candidate is None or readings[name] < readings[candidate]:
            candidate = name
    return candidate
