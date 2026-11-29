def hidden_batch(rows, weights, bias):
    import numpy as np

    if not rows:
        return []
    z = np.asarray(rows) @ np.asarray(weights) + np.asarray(bias)
    return np.maximum(0, z).tolist()
