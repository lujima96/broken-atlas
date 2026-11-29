import numpy as np
import pandas as pd

CATEGORICAL = ("job", "housing", "loan", "poutcome")
NUMERIC = ("previous", "pdays")
INPUT_FIELDS = CATEGORICAL + NUMERIC


def load_records(path):
    frame = pd.read_csv(path, sep=";")
    if not {*INPUT_FIELDS, "y"}.issubset(frame.columns):
        raise ValueError("required Bank Marketing columns are missing")
    if not frame["y"].isin(["yes", "no"]).all():
        raise ValueError("labels must be yes or no")
    return frame


def select_inputs(frame):
    selected = frame.loc[:, list(INPUT_FIELDS)].copy()
    selected["pdays"] = selected["pdays"].replace(999, np.nan)
    return selected


def split_in_order(frame):
    n = len(frame)
    train_end, validation_end = 3 * n // 5, 4 * n // 5
    parts = {
        "train": frame.iloc[:train_end],
        "validation": frame.iloc[train_end:validation_end],
        "test": frame.iloc[validation_end:],
    }
    if any(part.empty or part["y"].nunique() != 2 for part in parts.values()):
        raise ValueError("each partition needs both classes")
    return parts


def labels(frame):
    return (frame["y"] == "yes").astype(int).to_numpy()
