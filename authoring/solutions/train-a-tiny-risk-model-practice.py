def training_losses(rows, labels, steps, rate):
    import numpy as np

    x, y = np.asarray(rows, dtype=float), np.asarray(labels, dtype=float)
    w = np.zeros(x.shape[1])
    b = 0.0
    curve = []
    for step in range(steps + 1):
        z = x @ w + b
        curve.append(f"{np.logaddexp(0, np.where(y == 1, -z, z)).mean():.4f}")
        if step < steps:
            p = np.exp(-np.logaddexp(0, -z))
            r = p - y
            w -= rate * (x.T @ r / len(x))
            b -= rate * r.mean()
    return curve
