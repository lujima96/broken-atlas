def summarize_charges(charges):
    import numpy as np

    values = np.asarray(charges, dtype="float64")
    if len(values) == 0:
        return {"count": 0, "mean": "", "std": ""}
    return {"count": len(values), "mean": f"{np.mean(values):.2f}", "std": f"{np.std(values, ddof=0):.2f}"}
