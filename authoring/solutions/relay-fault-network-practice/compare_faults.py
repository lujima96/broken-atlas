import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
from fault_data import datasets
from network import forward, gradient_error, initialize, loss, sigmoid, train
from report_tools import score, write_losses

STEPS = 350
RATE = .18
SEED = 130


def linear_fit(x, y):
    """The single-layer comparison from the preceding NumPy chapter."""
    w, b = np.zeros(x.shape[1]), 0.
    for _ in range(STEPS):
        residual = sigmoid(x @ w + b) - y
        w -= RATE * (x.T @ residual / len(x))
        b -= RATE * residual.mean()
    return w, b


def metrics(logits, y):
    predicted = logits >= 0
    return {"accuracy": float(np.mean(predicted == y)), "log_loss": loss(logits, y),
            **score(y, predicted)}


def compare(data):
    x_train, y_train = data["train"]
    w, b = linear_fit(x_train, y_train)
    parameters, trajectory = train(x_train, y_train, steps=STEPS, rate=RATE, seed=SEED)
    # Pick a fixed early probe and verify its pre-activations are away from the ReLU kink.
    probe_x, probe_y = x_train[:4], y_train[:4]
    probe_parameters = initialize(x_train.shape[1], 6, SEED)
    check = gradient_error(probe_x, probe_y, probe_parameters)
    report = {
        "rows": {name: len(rows) for name, (rows, _) in data.items()},
        "shape": {name: list(value.shape) for name, value in parameters.items()},
        "gradient_max_error": check,
        "training": {"steps": STEPS, "rate": RATE, "seed": SEED},
    }
    for name in ("validation", "test"):
        x, y = data[name]
        report[name] = {"linear": metrics(x @ w + b, y), "network": metrics(forward(x, parameters)[0], y)}
    return report, parameters, trajectory


def main():
    parser = argparse.ArgumentParser(description="Train and compare small synthetic sensor models.")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        report, parameters, trajectory = compare(datasets())
        if args.out.exists():
            raise FileExistsError("choose a new output directory")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=args.out.parent) as directory:
            staged = Path(directory) / "run"
            staged.mkdir()
            (staged / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            (staged / "parameters.json").write_text(json.dumps(
                {name: value.tolist() for name, value in parameters.items()}, indent=2
            ) + "\n", encoding="utf-8")
            write_losses(staged, trajectory)
            staged.rename(args.out)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    print("Wrote the network, gradient check, loss curve, and held-out comparison.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
