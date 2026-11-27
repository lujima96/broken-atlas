def dispatch_priority(weights, capacity):
    loaded = []
    skipped = 0
    for weight in weights:
        if weight <= 0:
            skipped += 1
            continue
        if weight > capacity:
            break
        loaded.append(weight)
        capacity -= weight
    return [loaded, skipped, capacity]
