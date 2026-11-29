def loss_after_one_step(values, labels, weights, rate):
    import numpy as np

    x, y = np.asarray(values), np.asarray(labels)
    w1, b1, w2, b2 = weights
    z1 = x * w1 + b1
    h = np.maximum(0, z1)
    logits = h * w2 + b2
    initial = np.logaddexp(0, np.where(y == 1, -logits, logits)).mean()
    p = np.exp(-np.logaddexp(0, -logits))
    dlogits = (p - y) / len(x)
    dz = dlogits * w2 * (z1 > 0)
    w1 -= rate * (x * dz).sum()
    b1 -= rate * dz.sum()
    w2 -= rate * (h * dlogits).sum()
    b2 -= rate * dlogits.sum()
    logits = np.maximum(0, x * w1 + b1) * w2 + b2
    after = np.logaddexp(0, np.where(y == 1, -logits, logits)).mean()
    return [f"{initial:.4f}", f"{after:.4f}"]
