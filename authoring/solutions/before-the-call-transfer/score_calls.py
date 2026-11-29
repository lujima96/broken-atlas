import numpy as np
from sklearn.metrics import average_precision_score

MISSED_COST = 9
MAX_CALL_RATE = 0.20
GRID = tuple(step / 20 for step in range(1, 21)) + (1.01,)


def decision_metrics(actual, alerts):
    actual, alerts = np.asarray(actual, dtype=bool), np.asarray(alerts, dtype=bool)
    if actual.shape != alerts.shape or actual.ndim != 1:
        raise ValueError("need one decision per row")
    tp = int(np.sum(actual & alerts))
    fp = int(np.sum(~actual & alerts))
    fn = int(np.sum(actual & ~alerts))
    tn = int(np.sum(~actual & ~alerts))
    return {
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "call_rate": float(alerts.mean()) if len(alerts) else None,
    }


def average_precision(actual, scores):
    return float(average_precision_score(actual, scores))


def choose_policy(actual, scores):
    scores = np.asarray(scores)
    options = []
    for cutoff in GRID:
        alerts = scores >= cutoff
        result = decision_metrics(actual, alerts)
        if MAX_CALL_RATE is not None and float(alerts.mean()) > MAX_CALL_RATE:
            continue
        options.append((result["fp"] + MISSED_COST * result["fn"], -cutoff))
    cost, negative_cutoff = min(options)
    return -negative_cutoff, cost
