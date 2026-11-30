import unittest
from grounding import validate_answer


class Regression(unittest.TestCase):
    def test_invented_quote_is_rejected(self):
        answer={"status":"answered","answer":"Noon.","citations":[{"id":"p1","quote":"noon"}]}
        with self.assertRaises(ValueError):
            validate_answer(answer,{"p1":"opens at dawn"},1)
