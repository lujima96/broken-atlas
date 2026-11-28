from itertools import zip_longest


def predict(charge, threshold):
    return charge is not None and charge <= threshold


def score(actual, predicted):
    counts = {"tp": 0, "fp": 0, "tn": 0, "fn": 0}
    for label, alert in zip_longest(actual, predicted):
        if label is None or alert is None:
            raise ValueError("label and prediction counts differ")
        if label:
            counts["tp" if alert else "fn"] += 1
        else:
            counts["fp" if alert else "tn"] += 1
    tp, fp, fn = counts["tp"], counts["fp"], counts["fn"]
    return {
        **counts,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
    }


def evaluate(rows, threshold):
    return score((row.outage for row in rows), (predict(row.charge, threshold) for row in rows))


def candidates_from_train(rows):
    return [-1.0, *sorted({row.charge for row in rows if row.charge is not None})]


def select_threshold(rows, candidates, missed_cost):
    def ranking(threshold):
        result = evaluate(rows, threshold)
        return (result["fp"] + missed_cost * result["fn"], threshold)

    return min(candidates, key=ranking)
