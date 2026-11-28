import argparse
import csv
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from clean_events import EVENT_FIELDS, clean_events, read_cutoffs
from window_features import FEATURE_FIELDS, build_features

REJECT_FIELDS = ("row", "event_id", "reason")


def write_table(path, fields, data):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)


def run_pipeline(events_path, cutoffs_path, output):
    if output.exists():
        raise FileExistsError("choose a new output directory")
    with events_path.open(encoding="utf-8", newline="") as source:
        events, rejected = clean_events(source)
    with cutoffs_path.open(encoding="utf-8", newline="") as source:
        cutoffs = read_cutoffs(source)
    features = build_features(events, cutoffs)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as staging:
        staged = Path(staging) / "dataset"
        staged.mkdir()
        write_table(staged / "clean.csv", EVENT_FIELDS, events)
        write_table(staged / "rejected.csv", REJECT_FIELDS, rejected)
        write_table(staged / "features.csv", FEATURE_FIELDS, features)
        staged.rename(output)
    return len(events), len(rejected), len(features)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build Beacon Ledger feature windows.")
    parser.add_argument("events", type=Path)
    parser.add_argument("cutoffs", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        clean, rejected, features = run_pipeline(args.events, args.cutoffs, args.out)
    except (OSError, ValueError, csv.Error) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"Clean events: {clean}; rejected: {rejected}; feature rows: {features}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
