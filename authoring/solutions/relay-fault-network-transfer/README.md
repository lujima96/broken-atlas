# Relay Fault Network

Build a two-layer network with NumPy to detect disagreement between two
synthetic signal inputs. The fixture assigns label one in the two opposite-sign
quadrants. This supplies a clean test of a nonlinear decision boundary.

## Reproduce the run

Use Python 3.12. Open a terminal in the extracted folder and run
`python -m venv .venv`. Activate it with `source .venv/bin/activate` or
`.venv\Scripts\Activate.ps1` in PowerShell. Then run:

```sh
python -m pip install -r requirements.txt
python -m unittest -v test_gradients network_contract
python compare_faults.py --out comparison
```

Use a new output directory for each run. The fixture produces independent,
balanced training, validation, and test sets using fixed seeds. Both models
use the same training rows and the same fixed zero-logit decision rule on
later rows. All model settings are fixed before the comparison.

- `report.json` contains input counts, parameter shapes, maximum gradient
  error, and validation and test results for both models.
- `parameters.json` contains all fitted network weights and biases.
- `loss.svg` plots training loss. `loss.csv` contains every plotted value.

## Explain what changed

This variant uses identity activation. The rest of the experiment stays the
same, including the seed, width, decision rule, and data. In the backwards
pass the identity derivative passes each hidden gradient through unchanged.

The test performance returns to the vicinity of the linear model. Algebra
explains the result. X @ W1 followed by @ w2 is X @ (W1 @ w2).
The two biases also combine into one intercept. Explain why two affine
calculations still give one linear boundary, and demonstrate how the
finite-difference check detects a sign error even for this simpler model.
