def update_once(rows, labels, weights, bias, rate):
    import numpy as np

    x, w, y = np.asarray(rows), np.asarray(weights, dtype=float), np.asarray(labels)
    logits = x @ w + bias
    p = np.exp(-np.logaddexp(0.0, -logits))
    residual = p - y
    w = w - rate * (x.T @ residual / len(x))
    bias -= rate * residual.mean()
    return {"weights": [f"{value:.3f}" for value in w], "bias": f"{bias:.3f}"}
