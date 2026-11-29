def roll_back(current, previous, available):
    if previous is not None and available:
        return {"current": previous, "previous": None}
    return {"current": current, "previous": previous}
