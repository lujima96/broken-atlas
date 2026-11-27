def count_states(records):
    counts = {}
    for record in records:
        state = record.get("state", "unknown")
        counts[state] = counts.get(state, 0) + 1
    return counts
