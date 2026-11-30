import unittest
from policy import validate_reading
from settings import MAX_CHARGE


class Regression(unittest.TestCase):
    def test_boolean_is_not_a_measurement(self):
        self.assertIsNone(validate_reading({"station":"north","charge":True}, MAX_CHARGE))
