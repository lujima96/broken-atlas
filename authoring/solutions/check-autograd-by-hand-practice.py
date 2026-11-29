def relu_weight_gradient(weight, inputs, labels):
    if not inputs:
        return "0.000"
    total = 0
    for value, label in zip(inputs, labels):
        z = weight * value
        if z > 0:
            total += 2 * (z - label) * value
    return f"{total / len(inputs):.3f}"
