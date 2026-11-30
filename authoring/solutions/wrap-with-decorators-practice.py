def retry_calls(outcomes, limit):
    attempts = 0
    for outcome in outcomes[:max(0, limit)]:
        attempts += 1
        if outcome == "ok":
            return [attempts, True]
    return [attempts, False]
