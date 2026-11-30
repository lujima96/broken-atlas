def cursor_page(rows, after, limit):
    ids = sorted(row["id"] for row in rows if after is None or row["id"] > after)
    page = ids[:limit]
    return {"items": page, "next": page[-1] if len(ids) > limit else None}
