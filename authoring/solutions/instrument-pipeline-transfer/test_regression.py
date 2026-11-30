import unittest
from tools import transaction


class Regression(unittest.TestCase):
    def test_failed_transaction_restores_store(self):
        store = {"north": 40}
        with self.assertRaises(ValueError):
            with transaction(store):
                store["north"] = 55
                raise ValueError("out of range")
        self.assertEqual(store, {"north": 40})
