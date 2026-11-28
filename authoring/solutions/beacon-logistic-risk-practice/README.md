# Beacon Logistic Risk

Use Python 3.12 and install the pinned NumPy version in an isolated environment.
From the extracted project directory, run:

```sh
python -m venv .venv
```

Activate the environment with `source .venv/bin/activate` or use
`.venv\Scripts\Activate.ps1` in PowerShell. Then run:

```sh
python -m pip install -r requirements.txt
python -m unittest -v test_risk risk_contract
python fit_risk.py data/features.csv data/outages.csv --out evaluation
```

Run `python generate_fixture.py` to regenerate the bundled inputs. The 120-day
synthetic timeline extends the previous fixture to April. Fit the transform
and weights on the early training period and select a risk threshold on
validation. The March test from the prior chapter is retired. Compare both
rules on the 116 eligible April rows using observed next-day outages. A
label horizon must finish before its period ends. Cutoffs without full
follow-up are excluded.

- `loss.svg` shows training log loss from the zero-weight starting point through 180 gradient updates. Open it in a browser.
- `loss.csv` provides every plotted value.
- `report.json` records feature names, fitted parameters, split counts, the validation-selected threshold, and precision, recall, and error counts for both later-period models.

## What the comparison shows

The learned model uses mean charge, charge standard deviation, and an indicator
for missing history. Missing numeric values are replaced by their training
means. That gives zero standardized numeric features while leaving the indicator
available. Scaling uses training statistics. The older rule alerts at or below
the frozen charge threshold of 45 and stays silent with missing charge.

The three-feature model gets 16 of 29 April outages compared with 14 for the
older rule. Both have 50% precision. The model improves recall at the cost of
two additional false alarms in this run. Training loss falls from about 0.693
to 0.529. This is a check that the optimizer is moving on training data.
Later decisions still need the held-out counts. Correlation in the synthetic
fixture does not establish that a feature causes outages.
