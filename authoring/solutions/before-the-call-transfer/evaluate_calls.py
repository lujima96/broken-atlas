import argparse
import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from bank_data import INPUT_FIELDS, labels, load_records, select_inputs, split_in_order
from bank_models import build_models
from score_calls import MAX_CALL_RATE, MISSED_COST, average_precision, choose_policy, decision_metrics


def evaluation(path):
    frame = load_records(path)
    parts = split_in_order(frame)
    training, validation, later = (parts[name] for name in ("train", "validation", "test"))
    x_train, y_train = select_inputs(training), labels(training)
    x_validation, y_validation = select_inputs(validation), labels(validation)
    models = build_models()
    validation_scores, ap_validation = {}, {}
    for name, model in models.items():
        model.fit(x_train, y_train)
        validation_scores[name] = model.predict_proba(x_validation)[:, 1]
        ap_validation[name] = average_precision(y_validation, validation_scores[name])
    chosen = max(("logistic", "tree"), key=ap_validation.get)
    cutoff, cost = choose_policy(y_validation, validation_scores[chosen])

    x_test, y_test = select_inputs(later), labels(later)
    heldout_scores = {name: model.predict_proba(x_test)[:, 1] for name, model in models.items()}
    alerts = heldout_scores[chosen] >= cutoff
    has_history = later["pdays"].to_numpy() != 999
    groups = {}
    for name, mask in (("prior_contact", has_history), ("no_prior_contact", ~has_history)):
        groups[name] = {"rows": int(mask.sum()), **decision_metrics(y_test[mask], alerts[mask])}

    summary = {
        "features": list(INPUT_FIELDS),
        "partitions": {
            name: {"rows": len(piece), "positive_rate": float(labels(piece).mean())}
            for name, piece in parts.items()
        },
        "validation_average_precision": ap_validation,
        "selected_model": chosen,
        "threshold": cutoff,
        "validation_cost": cost,
        "validation_call_rate": float((validation_scores[chosen] >= cutoff).mean()),
        "missed_positive_cost": MISSED_COST,
        "max_validation_call_rate": MAX_CALL_RATE,
        "test_average_precision": {
            name: average_precision(y_test, scores) for name, scores in heldout_scores.items()
        },
        "test_selected_policy": decision_metrics(y_test, alerts),
        "test_by_history": groups,
    }
    errors = [
        (int(index), "prior_contact" if history else "no_prior_contact", float(risk),
         "missed_subscription" if actual else "unproductive_call")
        for index, history, risk, actual, alert in zip(later.index, has_history, heldout_scores[chosen], y_test, alerts)
        if actual != alert
    ]
    return summary, errors


def main():
    parser = argparse.ArgumentParser(description="Evaluate a pre-call subscription model on later campaign rows.")
    parser.add_argument("data", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        summary, errors = evaluation(args.data)
        if args.out.exists():
            raise FileExistsError("choose a new output directory")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=args.out.parent) as directory:
            staged = Path(directory) / "evaluation"
            staged.mkdir()
            (staged / "report.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
            with (staged / "errors.csv").open("w", encoding="utf-8", newline="") as file:
                writer = csv.writer(file, lineterminator="\n")
                writer.writerow(["row_index", "history", "score", "error"])
                writer.writerows(errors)
            staged.rename(args.out)
    except (ValueError, TypeError, OSError, csv.Error) as error:
        print(error, file=sys.stderr)
        return 1
    print("Wrote campaign evaluation and error slices.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
