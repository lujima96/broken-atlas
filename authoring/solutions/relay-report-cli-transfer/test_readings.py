import unittest

from readings import load_readings, parse_line


class ReadingTests(unittest.TestCase):
    def test_negative_charge_is_invalid(self):
        with self.assertRaises(ValueError):
            parse_line("East,-1")

    def test_duplicate_policy(self):
        readings, count = load_readings(["East,3", "East,2"])
        self.assertEqual(readings, {"East": 3})
        self.assertEqual(count, 0)
