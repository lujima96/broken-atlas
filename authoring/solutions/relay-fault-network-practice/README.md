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

Start with one row and trace the two affine operations. The hidden ReLU
changes the decision geometry by clipping negative preactivations to zero.
During the backwards pass this also blocks that part of the gradient. The
numerical test changes one weight to compare the reported slope with actual
nearby losses. Use values away from zero so that both perturbations remain
on the same side of a ReLU corner.

The held-out result on this fixture is near half correct for the linear
comparison and perfect for the two-layer network. This controlled dataset
contains a clean relationship known when it was generated. In a project
walkthrough, explain the boundary, show the gradient test failing after a
deliberate sign bug, and describe what changed when you removed ReLU. The
results describe this fixture. Real-world measurements require separate
validation, and training loss alone cannot establish later accuracy.
