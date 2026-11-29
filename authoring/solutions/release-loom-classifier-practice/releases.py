"""Validate immutable release manifests and select a version durably."""

from dataclasses import dataclass
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

import torch

from loom_model import build_model


@dataclass(frozen=True)
class Release:
    name: str
    model: torch.nn.Module
    normalizer: str
    sha256: str


def valid_name(name):
    return isinstance(name, str) and re.fullmatch(r"[a-z][a-z0-9-]{0,31}", name) is not None


def load_release(registry, name):
    if not valid_name(name):
        raise ValueError("Use a version name with letters, numbers, and hyphens.")
    directory = registry / name
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if (manifest.get("version") != name or manifest.get("format") != 1
            or manifest.get("normalizer") not in {"scale", "invert", "half"}):
        raise ValueError("The release manifest is inconsistent.")
    weights = (directory / "weights.pt").read_bytes()
    digest = hashlib.sha256(weights).hexdigest()
    if digest != manifest.get("sha256"):
        raise ValueError("The stored checkpoint failed its SHA-256 check.")
    saved = torch.load(BytesIO(weights), weights_only=True, map_location="cpu")
    if (saved.get("format") != 1 or saved.get("kind") != "mlp" or saved.get("width") != 64
            or saved.get("dropout") not in {0, .25}):
        raise ValueError("Use the selected MLP checkpoint from The Loom Foundry.")
    model = build_model(saved["kind"], saved["width"], saved["dropout"])
    model.load_state_dict(saved["state_dict"])
    model.eval()
    return Release(name, model, manifest["normalizer"], digest)


def read_pointer(registry):
    status = json.loads((registry / "active.json").read_text(encoding="utf-8"))
    current, previous = status.get("current"), status.get("previous")
    if not valid_name(current) or (previous is not None and (not valid_name(previous) or previous == current)):
        raise ValueError("The active release pointer is invalid.")
    return {"current": current, "previous": previous}


def write_pointer(registry, current, previous):
    root = Path(registry)
    temp = None
    try:
        with NamedTemporaryFile(mode="w", dir=root, prefix="pointer-", encoding="utf-8", delete=False) as handle:
            temp = Path(handle.name)
            json.dump({"current": current, "previous": previous}, handle)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        temp.replace(root / "active.json")
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def activate(registry, name):
    load_release(registry, name)
    try:
        current = read_pointer(registry)["current"]
    except FileNotFoundError:
        current = None
    if name != current:
        write_pointer(registry, name, current)


def rollback(registry):
    target = read_pointer(registry)["previous"]
    if target is None:
        raise ValueError("No earlier release is available for rollback.")
    load_release(registry, target)
    write_pointer(registry, target, None)
