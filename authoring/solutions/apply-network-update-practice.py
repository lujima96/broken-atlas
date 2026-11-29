def updated_values(weights, gradient, rate):
    import numpy as np
    next_values = np.asarray(weights) - rate * np.asarray(gradient)
    return [f"{value:.2f}" for value in next_values]
