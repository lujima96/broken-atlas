def token_bucket(times, capacity, rate):
    tokens = capacity
    last = times[0] if times else 0
    result = []
    for now in times:
        tokens = min(capacity, tokens + (now - last) * rate)
        last = now
        if tokens >= 1:
            tokens -= 1
            result.append(200)
        else:
            result.append(429)
    return result
