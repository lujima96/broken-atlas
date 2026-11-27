def first_blocker(weights, capacity):
    remaining = capacity
    for weight in weights:
        if weight <= 0:
            continue
        if weight > remaining:
            return weight
        remaining -= weight
    return None
