def gate_status(wind, staffed):
    if wind >= 8:
        return "barred"
    if staffed:
        return "escorted"
    return "waiting"
