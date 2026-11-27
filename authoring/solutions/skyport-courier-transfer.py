def load_reserve(weights, capacity, reserve):
    loaded = []
    total = 0
    for weight in weights:
        if weight <= 0:
            continue
        if total + weight > capacity - reserve:
            break
        loaded.append(weight)
        total += weight
    return loaded
