def scale_later(training, later):
    import numpy as np

    observed = np.array([charge for charge, _ in training if charge is not None])
    center = float(observed.mean()) if observed.size else 0.0
    scale = (float(observed.std()) or 1.0) if observed.size else 1.0
    return [[f"{((center if charge is None else charge) - center) / scale:.2f}", flag]
            for charge, flag in later]
