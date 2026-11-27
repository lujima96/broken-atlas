def dispatch_skiff(weights, capacity, reserve):
    remaining = capacity - reserve
    if remaining < 0:
        remaining = 0
    accepted = []
    rejected = 0
    for weight in weights:
        if weight <= 0 or weight > remaining:
            rejected += 1
            continue
        accepted.append(weight)
        remaining -= weight
    return [accepted, rejected, remaining]
