def keep_first_valid(rows):
    kept, rejected, seen = [], [], set()
    for index, (event_id, charge) in enumerate(rows, start=1):
        if type(charge) is not int or not 0 <= charge <= 1000:
            rejected.append([index, "invalid_charge"])
        elif event_id in seen:
            rejected.append([index, "duplicate_id"])
        else:
            kept.append([event_id, charge])
            seen.add(event_id)
    return {"kept": kept, "rejected": rejected}
