import unittest

from beacon_status import is_low


class LowChargeTests(unittest.TestCase):
    def test_boundary(self):
        self.assertFalse(is_low(3))

    def test_below_cutoff(self):
        self.assertTrue(is_low(2))
