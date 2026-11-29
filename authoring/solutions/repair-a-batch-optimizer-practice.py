def repair_training(starts, rate, weight):
    trace = []
    for target in starts:
        gradient = 2 * (weight - target)
        weight -= rate * gradient
        trace.append(f"{weight:.3f}")
    return trace
