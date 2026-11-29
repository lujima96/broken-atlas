def first_layer_gradient(rows, preactivation, output_weights, dlogits):
    import numpy as np

    x = np.asarray(rows)
    dz = (np.asarray(dlogits)[:, None] * np.asarray(output_weights)) * (np.asarray(preactivation) > 0)
    dw = x.T @ dz
    return {"w1": [[f"{item:.2f}" for item in row] for row in dw],
            "b1": [f"{item:.2f}" for item in dz.sum(axis=0)]}
