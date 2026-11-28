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
training candidate values on validation data with a missed outage costing 2
and a false alarm costing 1. Keep the later test period fixed for the report.
The always-healthy baseline predicts no alerts.

- `report.json` records boundaries, discarded rows, thresholds, and test confusion
  counts, precision, and recall. Undefined ratios appear as JSON null.
- `errors.csv` lists missed outages and false alarms for the tuned test model.

## Error analysis

The training and validation selections both alert at charge 45 or below. On
the 72 held-out cutoffs, the tuned rule caught 13 of 24 outages and raised 3
false alarms. The always-healthy baseline missed all 24 outages. Of the 16
alerts the model made, 13 were correct, so precision was 81.25%. Recall was
about 54.17%.

Inspect the held-out errors for failure patterns. Several missed outages had
relatively high charge, which is expected because the generator lets some
healthy-looking stations still fail. Missing histories also receive no alert,
so measure their error rate separately before selecting a production policy.
If you want to change the rule, return to training and validation and reserve
another future test period. The sample shows evaluation mechanics and its
synthetic outage rates should not be used to estimate real-world performance.
