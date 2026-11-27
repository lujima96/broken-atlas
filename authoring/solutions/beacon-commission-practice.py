def commission_beacon(start_text, deliveries, storm):
    fuel = int(start_text)
    for amount in deliveries:
        if amount > 0:
            fuel += amount
    if fuel <= 0:
        return "dark"
    if storm and fuel < 4:
        return "shielded"
    return "lit"
