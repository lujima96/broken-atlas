# Beacon Failure Forecast

Use Python 3.12. The project uses the standard library. From the project folder,
run the tests and create an evaluation in a new directory.

```sh
python -m unittest -v test_forecast forecast_contract
python forecast.py data/features.csv data/outages.csv --out evaluation
```

The fixture includes 360 synthetic beacon cutoffs over 90 days. Run
`python generate_fixture.py` to recreate both inputs. Each feature row has the
same columns as the Survey Archive export. The generated count, mean, and spread
represent either two observations in the preceding hour or missing history.
The separate outage log represents what happened later.

The target is one or more outages for the same beacon in the 24-hour interval
starting at its cutoff. The interval includes the cutoff and excludes its
24-hour endpoint. The earlier training and validation periods discard labels
that cross a split boundary. The final rows without 24 hours of follow-up are
also removed.

The model alerts at or below its chosen mean-charge threshold. Missing history
defaults to no alert. Train with equal costs, then reselect a threshold from the
training candidate values on validation data with a missed outage costing 5
and a false alarm costing 1. Keep the later test period fixed for the report.
The always-healthy baseline predicts no alerts.

- `report.json` records boundaries, discarded rows, thresholds, and test confusion
  counts, precision, and recall. Undefined ratios appear as JSON null.
- `errors.csv` lists missed outages and false alarms for the tuned test model.

## Error analysis

The training rule alerts at 45. The higher validation cost selects charge 80
as the alert threshold. On 72 held-out cutoffs it caught 23 of 24 outages
and raised 30 false alarms. Recall rose to about 95.83% at 43.40% precision.
The always-healthy policy missed all 24 outages. Compare false-alarm load with
the cost of missing an outage before choosing which threshold to operate.

Missing histories receive no alert. Check those rows separately before
changing that policy. The fixture is synthetic and its observed costs and
rates describe this lab.
