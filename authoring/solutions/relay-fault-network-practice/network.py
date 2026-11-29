import numpy as np

PARAMETER_NAMES = ("w1", "b1", "w2", "b2")


def initialize(inputs, width, seed):
    rng = np.random.default_rng(seed)
    return {
        "w1": rng.normal(0, np.sqrt(2 / inputs), size=(inputs, width)),
        "b1": np.zeros(width),
        "w2": rng.normal(0, 1 / np.sqrt(width), size=width),
        "b2": np.array(0.),
    }


def sigmoid(logits):
    return np.exp(-np.logaddexp(0., -np.asarray(logits, dtype=float)))


def loss(logits, labels):
    return float(np.logaddexp(0., np.where(labels == 1, -logits, logits)).mean())


def forward(x, parameters):
    preactivation = x @ parameters["w1"] + parameters["b1"]
    hidden = np.maximum(0., preactivation)
    logits = hidden @ parameters["w2"] + parameters["b2"]
    return logits, preactivation, hidden


def backward(x, labels, parameters, cache):
    logits, preactivation, hidden = cache
    dlogits = (sigmoid(logits) - labels) / len(x)
    dhidden = dlogits[:, None] * parameters["w2"]
    dpreactivation = dhidden * (preactivation > 0)
    return {
        "w1": x.T @ dpreactivation,
        "b1": dpreactivation.sum(axis=0),
        "w2": hidden.T @ dlogits,
        "b2": np.asarray(dlogits.sum()),
    }


def gradient_error(x, labels, parameters, epsilon=1e-5):
    analytic = backward(x, labels, parameters, forward(x, parameters))
    maximum = 0.
    for name in PARAMETER_NAMES:
        for index in np.ndindex(parameters[name].shape):
            upper = parameters[name].copy()
            lower = parameters[name].copy()
            upper[index] += epsilon
            lower[index] -= epsilon
            plus = loss(forward(x, {**parameters, name: upper})[0], labels)
            minus = loss(forward(x, {**parameters, name: lower})[0], labels)
            numeric = (plus - minus) / (2 * epsilon)
            maximum = max(maximum, abs(float(analytic[name][index]) - numeric))
    return maximum


def train(x, labels, width=6, steps=350, rate=.18, seed=130):
    if x.ndim != 2 or x.shape[0] == 0 or x.shape[1] == 0 or labels.shape != (len(x),):
        raise ValueError("expected nonempty input with one label per row")
    if not np.isfinite(x).all() or not np.isin(labels, [0, 1]).all():
        raise ValueError("expected finite features and binary labels")
    if width <= 0 or steps < 0 or not np.isfinite(rate) or rate <= 0:
        raise ValueError("expected positive width and rate and nonnegative steps")
    parameters = initialize(x.shape[1], width, seed)
    cache = forward(x, parameters)
    curve = [loss(cache[0], labels)]
    for _ in range(steps):
        gradient = backward(x, labels, parameters, cache)
        parameters = {name: np.asarray(parameters[name] - rate * gradient[name]) for name in PARAMETER_NAMES}
        cache = forward(x, parameters)
        curve.append(loss(cache[0], labels))
    return parameters, curve
