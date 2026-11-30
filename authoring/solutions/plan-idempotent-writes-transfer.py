def scope_key(rows, owner, key, payload):
    for row in rows:
        if row["owner"] == owner and row["key"] == key:
            return [200, row["id"]] if row["payload"] == payload else [409, None]
    return [201, None]
