def scale_spread(training, later):
    import numpy as np

    parameters = []
    for index in range(2):
        observed = np.array([row[index] for row in training if row[index] is not None])
        center = float(observed.mean()) if observed.size else 0.0
        scale = (float(observed.std()) or 1.0) if observed.size else 1.0
        parameters.append((center, scale))
    return [[f"{((center if value is None else value) - center) / scale:.2f}"
             for value, (center, scale) in zip(row, parameters)] for row in later]
