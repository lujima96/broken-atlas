def repair_curve(weight, target, rate, steps):
    losses = [(weight - target) ** 2]
    for _ in range(steps):
        gradient = 2 * (weight - target)
        next_weight = weight - rate * gradient
        losses.append((next_weight - target) ** 2)
        weight = next_weight
    return [f"{loss:.2f}" for loss in losses]
