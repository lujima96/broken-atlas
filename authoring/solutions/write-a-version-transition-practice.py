def activate_version(current, previous, candidate, valid):
    if valid and candidate != current:
        return {"current": candidate, "previous": current}
    return {"current": current, "previous": previous}
