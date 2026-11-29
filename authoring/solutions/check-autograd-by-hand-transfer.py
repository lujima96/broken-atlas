def linear_gradients(rows, targets, weights, bias):
    if not rows:
        return ["0.000", "0.000", "0.000"]
    da = db = dc = 0
    for (a, b), label in zip(rows, targets):
        score = a * weights[0] + b * weights[1] + bias
        slope = 2 * (score - label)
        da += slope * a
        db += slope * b
        dc += slope
    return [f"{value / len(rows):.3f}" for value in (da, db, dc)]
