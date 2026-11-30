def access_status(user, owners, station):
    if not user:
        return 401
    if station not in owners:
        return 404
    return 200 if owners[station] == user else 403
