def load_courier(weights, capacity):
    total = 0
    loaded = []

    for weight in weights:
        if weight <= 0 or total + weight > capacity:
            continue
        loaded.append(weight)
        total += weight

    return loaded
