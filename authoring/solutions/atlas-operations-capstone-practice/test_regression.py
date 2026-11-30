import unittest
from risk import predict


class Regression(unittest.TestCase):
    def test_boolean_is_not_charge(self):
        with self.assertRaises(ValueError):
            predict({"version":"v1","weight":-1.,"bias":0.,"scale":1000.},True)
