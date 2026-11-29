# Loom Signal Classifier

Train a two-layer classifier from initialized weights on Fashion-MNIST.
Compare it with a fitted linear baseline, then reproduce predictions from
the selected weights. This CPU experiment uses 12,000 training and 2,000
validation images from a fixed permutation of the 60,000 development rows.
It evaluates both selected models on all 10,000 official test rows.

## Setup

Extract the ZIP and open a terminal in this folder. Use Python 3.12.
Create an environment with `python -m venv .venv`. Activate it with
`source .venv/bin/activate` on macOS/Linux or
`.venv\Scripts\Activate.ps1` in Windows PowerShell.
On Linux or Windows x86-64, install the pinned CPU dependencies.

```sh
python -m pip install -r requirements.txt
```

On Apple Silicon, use `python -m pip install numpy==2.2.6 torch==2.8.0`
instead. Keep the same Python and library versions when comparing reruns.
The first run needs internet access for the wheels and approximately 30 MB
of Fashion-MNIST data. Later runs can reuse the checked files in `data/`.

## Implement in this order

1. In `model.py`, build the two architectures. Then calculate the four
   derivatives in the small binary autograd example and compare them with
   independent NumPy calculations. Use the formulas in the first reading.
2. In `train.py`, repair `train_batch` and implement the sample-weighted
   epoch mean and evaluation. Use the supplied tests with tiny tensors first.
3. Implement checkpoint writing and reload, then make the fitting loop
   retain the earliest epoch that reaches the highest validation accuracy.
   Keep the supplied run configuration, split, and test evaluation.

Start with the tiny local checks. After the model and gradient comparison work,
run the walkthrough without needing any dataset. Use a new output directory
for each complete run.

```sh
python -m unittest -v test_training
python torch_walkthrough.py
python run_training.py --out results
```

The full CLI runs all native checks before training. It then writes
`mlp.pt`, `linear.pt`, `errors.csv`, and `run-report.json`. Import
`results/run-report.json` in the web lesson. Keep the checkpoint files
for the next deployment exercise. Keep generated weights and data out of
source control. Cite Fashion-MNIST’s [dataset repository and MIT license](
https://github.com/zalandoresearch/fashion-mnist) in a portfolio README.

## Review a mistake

Choose a test index from `results/errors.csv`. For example, run
`python inspect_example.py 17`, replacing 17 with your chosen index.
The script prints the official label and pixels. Compare it with the predicted
label and score. Use `run-report.json` to report counts for a common confusion.
Explain why that mistake makes sense for this dataset and suggest a change you
would evaluate using development data in a new experiment. Scores are model
probabilities; this experiment does not establish calibration.

Explain which checkpoint you selected, how you proved the reload preserved
logits, and what failed when the gradient reset was omitted. Compare both
models on the same official test rows and discuss the size of the gain.

## Independent experiment

Use dropout probability 0.25 immediately after the hidden ReLU. The fixed
settings supplied in this ZIP handle the experiment label. Add the dropout
layer to the two-layer classifier and verify training runs with stochastic
activations, while evaluation and the reloaded checkpoint are repeatable.
Keep the seed, split, hidden width, and update schedule. Compare validation
curves with your earlier run and describe what your held-out results show.
