def cache_trace(events, ttl):
    expires = {}
    log = []
    for time, action, key in events:
        if action == "write":
            expires.pop(key, None)
            log.append("write")
        elif key in expires and time < expires[key]:
            log.append("hit")
        else:
            expires[key] = time + ttl
            log.append("miss")
    return log
