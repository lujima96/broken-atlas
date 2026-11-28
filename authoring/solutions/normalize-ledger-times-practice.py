def normalize_events(rows):
    from datetime import datetime, timezone

    output = []
    for event_id, text in rows:
        try:
            value = datetime.fromisoformat(text.strip())
            if value.utcoffset() is not None:
                utc = value.astimezone(timezone.utc).isoformat(timespec="seconds")
                output.append([event_id, utc.replace("+00:00", "Z")])
        except (ValueError, OverflowError):
            continue
    return sorted(output, key=lambda row: (row[1], row[0]))
