def relu_gradient(z, upstream):
    import numpy as np

    return (np.asarray(upstream, dtype=int) * (np.asarray(z) > 0)).tolist()
