def add_mark(rows, mark):
    return {"original": rows, "updated": [row + [mark] for row in rows]}
