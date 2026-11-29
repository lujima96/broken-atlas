"""Make the linear baseline and the two-layer classifier."""

import numpy as np
import torch
from torch import nn


def build_model(kind, width, dropout):
    if kind == "linear":
        return nn.Sequential(nn.Flatten(), nn.Linear(784, 10))
    if kind != "mlp":
        raise ValueError(f"Unsupported model kind: {kind}")
    return nn.Sequential(
        nn.Flatten(),
        nn.Linear(784, width),
        nn.ReLU(),
        nn.Dropout(dropout),
        nn.Linear(width, 10),
    )


def gradient_error():
    """Compare autograd with a hand-derived two-layer binary gradient."""
    x = torch.tensor([[1., 2.], [-2., 1.]], dtype=torch.float64)
    y = torch.tensor([1., 0.], dtype=x.dtype)
    w1 = torch.tensor([[.5, -.6], [1., .2]], dtype=x.dtype, requires_grad=True)
    b1 = torch.tensor([.1, -.2], dtype=x.dtype, requires_grad=True)
    w2 = torch.tensor([.7, -.4], dtype=x.dtype, requires_grad=True)
    b2 = torch.tensor(.2, dtype=x.dtype, requires_grad=True)

    z = x @ w1 + b1
    hidden = z.relu()
    logits = hidden @ w2 + b2
    nn.functional.binary_cross_entropy_with_logits(logits, y).backward()

    x_np, y_np = x.numpy(), y.numpy()
    w1_np, b1_np, w2_np, b2_np = (param.detach().numpy() for param in (w1, b1, w2, b2))
    z_np = x_np @ w1_np + b1_np
    hidden_np = np.maximum(0, z_np)
    logits_np = hidden_np @ w2_np + b2_np
    probability = np.exp(-np.logaddexp(0, -logits_np))
    dlogits = (probability - y_np) / len(y_np)
    dz = dlogits[:, None] * w2_np * (z_np > 0)
    manual = (x_np.T @ dz, dz.sum(0), hidden_np.T @ dlogits, dlogits.sum())
    return max(float(np.max(np.abs(param.grad.numpy() - expected)))
               for param, expected in zip((w1, b1, w2, b2), manual))
