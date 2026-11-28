# Beacon Training Dataset

The bundled CSVs contain synthetic observations and prediction cutoffs.
Run the project with Python 3.12 from the extracted folder.

```sh
python -m venv .venv
```

Activate the environment with `source .venv/bin/activate` on Linux or macOS,
or `.venv\Scripts\Activate.ps1` in PowerShell. Then run:

```sh
python -m pip install -r requirements.txt
python -m unittest -v test_pipeline pipeline_contract
python pipeline.py data/events.csv data/cutoffs.csv --out dataset
```

Use a new output directory for each run. A failed import leaves the requested
directory unpublished. The command writes a summary to stdout and CSVs to
the output directory.

- `clean.csv` contains valid events with UTC timestamps, in timestamp, beacon,
  and ID order.
- `rejected.csv` retains the source record number, event ID, and reason. The
  header is record 1. Reasons include invalid shape and timestamps, missing
  identity or charge, invalid charge, and a repeated valid event ID.
- `features.csv` has one row per cutoff and beacon, with count, mean charge,
  and population standard deviation over the window.

[Feature definitions](docs/features.md) documents the interval, missingness
policy, and aggregation formulas. For the walkthrough, explain why a charge
of zero counts, why a cutoff-time reading is excluded, and what a test caught
when you deliberately included rows from the future.
