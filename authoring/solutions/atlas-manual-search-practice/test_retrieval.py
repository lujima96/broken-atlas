"""A learner regression for multiple relevant results and empty denominators."""

import unittest

from retrieval import evaluate_rankings


class RecallRegression(unittest.TestCase):
    def test_partial_recall_when_only_one_of_two_passages_is_retrieved(self):
        queries = [{"id": "q", "relevant": ["power", "maintenance"]}]
        rankings = {"q": [("misleading", 0.9), ("power", 0.8), ("other", 0.7)]}
        ratios = evaluate_rankings(queries, rankings, 3)
        self.assertEqual(ratios["recall_at_k"], 0.5)
        self.assertEqual(ratios["mrr_at_k"], 0.5)
