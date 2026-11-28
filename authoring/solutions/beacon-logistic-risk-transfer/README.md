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

This variant drops standard deviation. Mean charge uses a center and scale
fitted on training values. The missing-history indicator remains binary. The
old charge rule and the evaluation periods are identical to the first mission.

On the April holdout, this version catches 14 of 29 outages and raises 15
false alarms. The preceding three-feature fit caught 16 and raised 16 false
alarms. Training loss falls from about 0.693 to 0.538. Reducing the input set
changes what the model can learn. Compare these results as a defined
retrospective exercise. Any further modeling choices need a new held-out period.
