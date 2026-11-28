def row_scores(rows, weights, bias):
    import numpy as np

    if not rows:
        return []
    scores = np.array(rows) @ np.array(weights) + bias
    return [f"{value:.2f}" for value in scores]
