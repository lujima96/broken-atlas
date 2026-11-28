def alert_counts(pairs):
    counts = {"tp": 0, "fp": 0, "tn": 0, "fn": 0}
    for outage, alert in pairs:
        if outage:
            counts["tp" if alert else "fn"] += 1
        else:
            counts["fp" if alert else "tn"] += 1
    return counts
