from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fit_risk import evaluate

ROOT = Path(__file__).resolve().parent


class TrainingIsolation(unittest.TestCase):
    def test_later_feature_changes_do_not_refit_training(self):
        original = ROOT / "data/features.csv"
        outcomes = ROOT / "data/outages.csv"
        baseline, _ = evaluate(original, outcomes)
        first_row = original.read_text(encoding="utf-8").splitlines(keepends=True)
        changed = [first_row[0]]
        for line in first_row[1:]:
            beacon, time, count, charge, spread = line.strip().split(",")
            if count != "0" and time >= "2026-04-01T00:00:00Z":
                line = f"{beacon},{time},{count},999,999\n"
            changed.append(line)
        with TemporaryDirectory() as folder:
            modified = Path(folder) / "features.csv"
            modified.write_text("".join(changed), encoding="utf-8")
            result, _ = evaluate(modified, outcomes)
        for key in ("training_centers", "training_scales", "weights", "bias", "validation_threshold"):
            self.assertEqual(result[key], baseline[key])
        self.assertNotEqual(result["later_logistic"], baseline["later_logistic"])
