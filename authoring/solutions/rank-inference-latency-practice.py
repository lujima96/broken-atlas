def p95_latency(samples):
    from math import ceil
    if not samples:
        return None
    ordered = sorted(samples)
    return ordered[ceil(.95 * len(ordered)) - 1]
