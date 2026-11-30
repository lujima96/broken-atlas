import unittest
from data_source import dataset
from modeling import fit_and_evaluate
from settings import GAP


class Regression(unittest.TestCase):
    def test_declared_gap_is_respected(self):
        report=fit_and_evaluate(dataset())
        self.assertTrue(all(min(valid)-max(train)-1>=GAP for train,valid in report["folds"]))
