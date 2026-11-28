import argparse
import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
from logistic_model import FEATURE_NAMES, feature_matrix, fit_scaler, linear_scores, sigmoid, train, transform
from report_tools import score, write_losses
from risk_data import BASELINE_THRESHOLD, load_periods

MISSED_COST = 2
PROBABILITY_GRID = tuple(step / 20 for step in range(1, 21))


def choose_threshold(labels, risk):
    def ranking(threshold):
        counts = score(labels, risk >= threshold)
        return counts["fp"] + MISSED_COST * counts["fn"], -threshold

    return min(PROBABILITY_GRID, key=ranking)


def evaluate(features_path, outage_path):
    periods = load_periods(features_path, outage_path)
    training, validation, test = (periods[name] for name in ("train", "validation", "test"))
    if not training or not validation or not test:
        raise ValueError("need all three model development periods")
    train_raw = feature_matrix(training)
    centers, scales = fit_scaler(train_raw)
    train_x = transform(train_raw, centers, scales)
    train_y = np.array([row.outage for row in training], dtype=float)
    weights, bias, losses = train(train_x, train_y)

    validation_x = transform(feature_matrix(validation), centers, scales)
    validation_risk = sigmoid(linear_scores(validation_x, weights, bias))
    threshold = choose_threshold([row.outage for row in validation], validation_risk)

    test_x = transform(feature_matrix(test), centers, scales)
    risk = sigmoid(linear_scores(test_x, weights, bias))
    actual = [row.outage for row in test]
    old_rule = [row.charge is not None and row.charge <= BASELINE_THRESHOLD for row in test]
    report = {
        "features": list(FEATURE_NAMES),
        "row_counts": {name: len(rows) for name, rows in periods.items()},
        "training_centers": centers.tolist(),
        "training_scales": scales.tolist(),
        "weights": weights.tolist(),
        "bias": bias,
        "validation_threshold": threshold,
        "missed_outage_cost": MISSED_COST,
        "old_charge_threshold": BASELINE_THRESHOLD,
        "later_charge_rule": score(actual, old_rule),
        "later_logistic": score(actual, risk >= threshold),
    }
    return report, losses


def main():
    parser = argparse.ArgumentParser(description="Train a logistic outage model and report on fresh later cutoffs.")
    parser.add_argument("features", type=Path)
    parser.add_argument("outages", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        report, losses = evaluate(args.features, args.outages)
        if args.out.exists():
            raise FileExistsError("choose a new output directory")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=args.out.parent) as directory:
            staged = Path(directory) / "evaluation"
            staged.mkdir()
            (staged / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            write_losses(staged, losses)
            staged.rename(args.out)
    except (ValueError, OSError, csv.Error) as error:
        print(error, file=sys.stderr)
        return 1
    print("Wrote the later-period report and training loss curve.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
