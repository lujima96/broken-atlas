"""Fit on training batches, select with validation, and evaluate."""

from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader

from model import build_model
import settings


def train_batch(model, optimizer, inputs, targets):
    optimizer.zero_grad(set_to_none=True)
    logits = model(inputs)
    loss = nn.functional.cross_entropy(logits, targets)
    loss.backward()
    optimizer.step()
    return float(loss.detach())


def train_epoch(model, loader, optimizer):
    model.train()
    total_loss = 0.0
    total_count = 0
    for inputs, targets in loader:
        total_loss += train_batch(model, optimizer, inputs, targets) * len(targets)
        total_count += len(targets)
    return total_loss / total_count


def evaluate(model, loader):
    model.eval()
    confusion = torch.zeros((10, 10), dtype=torch.int64)
    errors = []
    total_loss = 0.0
    total_count = 0
    with torch.inference_mode():
        for inputs, targets in loader:
            logits = model(inputs)
            probabilities = logits.softmax(dim=1)
            confidence, guesses = probabilities.max(dim=1)
            total_loss += float(nn.functional.cross_entropy(logits, targets, reduction="sum"))
            pairs = targets * 10 + guesses
            confusion += torch.bincount(pairs, minlength=100).reshape(10, 10)
            for offset in (targets != guesses).nonzero(as_tuple=True)[0].tolist():
                errors.append((total_count + offset, int(targets[offset]),
                               int(guesses[offset]), round(float(confidence[offset]), 6)))
            total_count += len(targets)
    return {
        "count": total_count,
        "correct": int(confusion.trace()),
        "accuracy": int(confusion.trace()) / total_count,
        "loss": total_loss / total_count,
        "confusion": confusion.tolist(),
    }, errors


def save_checkpoint(path, model, kind, epoch):
    torch.save({
        "format": 1, "kind": kind, "width": settings.WIDTH, "dropout": settings.DROPOUT,
        "epoch": epoch, "state_dict": model.state_dict(),
    }, path)


def load_checkpoint(path: Path):
    saved = torch.load(path, map_location="cpu", weights_only=True)
    if saved["format"] != 1:
        raise ValueError("Unsupported checkpoint format.")
    model = build_model(saved["kind"], saved["width"], saved["dropout"])
    model.load_state_dict(saved["state_dict"])
    model.eval()
    return model, saved["epoch"]


def fit(kind, training, validation_loader, checkpoint):
    torch.manual_seed(settings.SEED)
    model = build_model(kind, settings.WIDTH, settings.DROPOUT)
    train_loader = DataLoader(training, batch_size=settings.BATCH_SIZE, shuffle=True,
                              generator=torch.Generator().manual_seed(settings.SEED))
    optimizer = torch.optim.Adam(model.parameters(), lr=settings.LEARNING_RATE)
    history = []
    best_accuracy = -1.0
    with torch.inference_mode():
        model.eval()
        probe = validation_loader.dataset.tensors[0][:16]
        original_logits = None
    for epoch in range(1, settings.EPOCHS + 1):
        train_loss = train_epoch(model, train_loader, optimizer)
        validation, _ = evaluate(model, validation_loader)
        accuracy = validation["accuracy"]
        history.append({"epoch": epoch, "train_loss": train_loss,
                        "validation_loss": validation["loss"], "validation_accuracy": accuracy})
        if accuracy > best_accuracy:
            best_accuracy = accuracy
            save_checkpoint(checkpoint, model, kind, epoch)
            with torch.inference_mode():
                original_logits = model(probe)
    reloaded, epoch = load_checkpoint(checkpoint)
    with torch.inference_mode():
        same_logits = torch.equal(original_logits, reloaded(probe))
    return reloaded, epoch, history, same_logits
