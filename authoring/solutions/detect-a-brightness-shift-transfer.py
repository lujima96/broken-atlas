def summarize_failures(statuses):
    count = len(statuses)
    if count == 0:
        return ["0.0", "0.0"]
    client = sum(400 <= status < 500 for status in statuses)
    server = sum(500 <= status < 600 for status in statuses)
    return [f"{100 * failures / count:.1f}" for failures in (client, server)]
