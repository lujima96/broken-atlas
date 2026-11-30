def editable_ids(user, rows):
    return sorted({row["id"] for row in rows if user and row["owner"] == user})
