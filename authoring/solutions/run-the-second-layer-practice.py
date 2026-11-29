def activated_scores(rows, w1, b1, w2, b2):
    import numpy as np

    if not rows:
        return []
    z = np.asarray(rows) @ np.asarray(w1) + np.asarray(b1)
    hidden = np.maximum(0, z)
    return [f"{value:.2f}" for value in hidden @ np.asarray(w2) + b2]
