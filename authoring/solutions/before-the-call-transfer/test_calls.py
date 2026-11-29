import unittest

import pandas as pd

from bank_data import INPUT_FIELDS, select_inputs


class AvailabilityTests(unittest.TestCase):
    def test_post_call_values_cannot_enter_features(self):
        raw = pd.DataFrame({
            "job": ["admin."], "housing": ["yes"], "loan": ["no"], "poutcome": ["nonexistent"],
            "previous": [0], "pdays": [999], "duration": [10], "y": ["no"],
        })
        changed = raw.assign(duration=4000, y="yes")
        earlier = select_inputs(raw)
        self.assertEqual(earlier.columns.tolist(), list(INPUT_FIELDS))
        pd.testing.assert_frame_equal(earlier, select_inputs(changed))
