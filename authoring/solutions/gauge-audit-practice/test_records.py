import unittest
from io import StringIO

from records import Reading, keep_readings, parse_readings


class ReadingTests(unittest.TestCase):
    def test_quoted_site_and_zero(self):
        source = StringIO('site,charge\n"West, Upper",0\n')
        self.assertEqual(parse_readings(source), [Reading("West, Upper", 0)])

    def test_ignores_invalid_rows(self):
        source = StringIO("site,charge\nRidge,-2\nHollow,offline\n")
        self.assertEqual(parse_readings(source), [])

    def test_duplicate_policy_preserves_first_position(self):
        readings = [Reading("West", 1), Reading("East", 2), Reading("West", 3)]
        expected = [Reading("West", 1), Reading("East", 2)]
        self.assertEqual(keep_readings(readings), expected)
