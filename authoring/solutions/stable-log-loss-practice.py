def batch_loss(logits, labels):
    import numpy as np

    values = np.asarray(logits)
    signed = np.where(np.asarray(labels) == 1, -values, values)
    return f"{np.logaddexp(0, signed).mean():.4f}"
