def beacon_state(charge, storm):
    if charge <= 0:
        return "dark"
    if storm and charge < 3:
        return "shielded"
    return "lit"
