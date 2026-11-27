def sum_usable(weights):
    total = 0
    for weight in weights:
        if weight > 0:
            total += weight
    return total
