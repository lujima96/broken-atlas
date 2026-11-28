import unittest

from history import Example, split_rows, utc_time


class SplitRegression(unittest.TestCase):
    def test_training_horizon_cannot_cross_validation_start(self):
        boundary = utc_time("2026-02-16T00:00:00Z")
        fits = Example("East", utc_time("2026-02-15T00:00:00Z"), 10.0)
        crosses = Example("East", utc_time("2026-02-15T00:00:01Z"), 10.0)
        parts = split_rows([fits, crosses], boundary, utc_time("2026-03-13T00:00:00Z"),
                           utc_time("2026-04-01T00:00:00Z"))
        self.assertEqual(parts["train"], [fits])
        self.assertEqual(parts["gap"], [crosses])
