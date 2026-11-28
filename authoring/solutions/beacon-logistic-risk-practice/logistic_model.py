import numpy as np

FEATURE_NAMES = ("mean_charge", "std_charge", "missing_history")


def feature_matrix(rows):
    return np.array([
        [row.charge, row.spread, float(row.charge is None)] for row in rows
    ], dtype=float).reshape((len(rows), len(FEATURE_NAMES)))


def fit_scaler(training):
    centers = np.zeros(training.shape[1])
    scales = np.ones(training.shape[1])
    for column in range(training.shape[1] - 1):
        values = training[:, column]
        observed = values[np.isfinite(values)]
        if observed.size:
            centers[column] = observed.mean()
            spread = observed.std()
            scales[column] = spread if spread else 1.0
    return centers, scales


def transform(raw, centers, scales):
    filled = np.where(np.isfinite(raw), raw, centers)
    return (filled - centers) / scales


def linear_scores(matrix, weights, bias):
    return matrix @ weights + bias


def sigmoid(logits):
    return np.exp(-np.logaddexp(0.0, -np.asarray(logits, dtype=float)))


def log_loss(logits, labels):
    signed = np.where(labels == 1, -logits, logits)
    return float(np.logaddexp(0.0, signed).mean())


def gradients(matrix, labels, weights, bias):
    residual = sigmoid(linear_scores(matrix, weights, bias)) - labels
    return matrix.T @ residual / len(matrix), float(residual.mean())


def train(matrix, labels, learning_rate=0.15, steps=180):
    if matrix.ndim != 2 or len(matrix) == 0 or labels.shape != (len(matrix),):
        raise ValueError("training needs a nonempty matrix with one label per row")
    if not np.isfinite(matrix).all() or not np.isin(labels, [0, 1]).all():
        raise ValueError("training expects finite features and binary labels")
    if not np.isfinite(learning_rate) or learning_rate <= 0 or steps < 0:
        raise ValueError("expected a positive learning rate and nonnegative step count")
    weights = np.zeros(matrix.shape[1])
    bias = 0.0
    losses = [log_loss(linear_scores(matrix, weights, bias), labels)]
    for _ in range(steps):
        dw, db = gradients(matrix, labels, weights, bias)
        weights -= learning_rate * dw
        bias -= learning_rate * db
        losses.append(log_loss(linear_scores(matrix, weights, bias), labels))
    return weights, bias, losses
