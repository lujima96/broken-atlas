def bias_training_curve(labels, rate):
    import numpy as np

    bias = 0.0
    y = np.asarray(labels)
    losses = []
    for step in range(3):
        signed = np.where(y == 1, -bias, bias)
        losses.append(f"{np.logaddexp(0, signed).mean():.4f}")
        if step < 2:
            p = np.exp(-np.logaddexp(0, -bias))
            bias -= rate * (p - y).mean()
    return losses
