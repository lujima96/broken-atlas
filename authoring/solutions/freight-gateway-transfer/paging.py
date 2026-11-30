import base64
import json
from settings import SORT_KEYS


def parse_limit(raw, default, maximum):
    if raw is None or raw == "":
        return default
    if not isinstance(raw, str) or not (raw.isascii() and raw.isdigit()):
        raise ValueError("limit must be a whole number")
    return min(max(int(raw), 1), maximum)


def encode_cursor(values):
    return base64.urlsafe_b64encode(json.dumps(values).encode()).decode()


def decode_cursor(text):
    if text is None or text == "":
        return None
    try:
        values = json.loads(base64.urlsafe_b64decode(text.encode("ascii")))
    except ValueError:
        raise ValueError("malformed cursor") from None
    if not isinstance(values, list) or len(values) != len(SORT_KEYS) or any(
            isinstance(value, bool) or not isinstance(value, (int, str)) for value in values):
        raise ValueError("malformed cursor")
    return values


def page(rows, cursor, limit):
    after = decode_cursor(cursor)

    def key(row):
        return [row[name] for name in SORT_KEYS]

    try:
        remaining = sorted((row for row in rows if after is None or key(row) > after), key=key)
    except TypeError:
        raise ValueError("cursor does not match the sort keys") from None
    items = remaining[:limit]
    return {"items": items, "next": encode_cursor(key(items[-1])) if len(remaining) > limit else None}
