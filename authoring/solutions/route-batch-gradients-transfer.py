def estimate_slopes(weight, epsilon):
    def loss_at(value):
        return 3 * value * value + 2

    difference = loss_at(weight + epsilon) - loss_at(weight - epsilon)
    return f"{difference / (2 * epsilon):.3f}"
