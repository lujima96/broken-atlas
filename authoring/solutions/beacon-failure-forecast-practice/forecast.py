import argparse
import csv
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory

from history import label_rows, load_features, load_outages, split_rows, utc_time
from model import candidates_from_train, evaluate, predict, select_threshold

MISSED_COST = 2
VAL_START = "2026-02-16T00:00:00Z"
TEST_START = "2026-03-13T00:00:00Z"
OBSERVED_THROUGH = "2026-04-01T00:00:00Z"


def forecast(features_path, outage_path):
    features = load_features(features_path)
    outages = load_outages(outage_path)
    parts = split_rows(label_rows(features, outages), utc_time(VAL_START),
                       utc_time(TEST_START), utc_time(OBSERVED_THROUGH))
    train, validation, test = (parts[name] for name in ("train", "validation", "test"))
    if not train or not validation or not test:
        raise ValueError("need nonempty train, validation, and test periods")
    candidates = candidates_from_train(train)
    fitted = select_threshold(train, candidates, missed_cost=1)
    tuned = select_threshold(validation, candidates, MISSED_COST)
    return {
        "row_counts": {name: len(rows) for name, rows in parts.items()},
        "split_plan": {"validation_start": VAL_START, "test_start": TEST_START,
                       "observed_through": OBSERVED_THROUGH, "horizon_hours": 24},
        "train_threshold": fitted,
        "validation_threshold": tuned,
        "validation_missed_cost": MISSED_COST,
        "test_baseline": evaluate(test, -1.0),
        "test_model": evaluate(test, tuned),
    }, test


def write_errors(path, rows, threshold):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["beacon", "cutoff", "mean_charge", "error"])
        for row in rows:
            alert = predict(row.charge, threshold)
            if alert != row.outage:
                writer.writerow([row.beacon, row.cutoff.isoformat().replace("+00:00", "Z"),
                                 row.charge, "missed_outage" if row.outage else "false_alarm"])


def main():
    parser = argparse.ArgumentParser(description="Fit and evaluate a beacon alert on later data.")
    parser.add_argument("features", type=Path)
    parser.add_argument("outages", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        report, test = forecast(args.features, args.outages)
        if args.out.exists():
            raise FileExistsError("choose a new output directory")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=args.out.parent) as directory:
            staged = Path(directory) / "forecast"
            staged.mkdir()
            (staged / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            write_errors(staged / "errors.csv", test, report["validation_threshold"])
            staged.rename(args.out)
    except (ValueError, OSError, csv.Error) as error:
        print(error, file=sys.stderr)
        return 1
    print("Wrote held-out metrics and errors.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
