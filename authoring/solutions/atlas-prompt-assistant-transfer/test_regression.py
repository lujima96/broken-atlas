import unittest
from validation import parse_reading
from settings import MAX_CHARGE


class Regression(unittest.TestCase):
    def test_boolean_rejected(self):
        with self.assertRaises(ValueError):
            parse_reading('{"station":"north","charge":true}', MAX_CHARGE)
