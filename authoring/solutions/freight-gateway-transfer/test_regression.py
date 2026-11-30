import unittest
from settings import CAPACITY, RATE
from limiter import TokenBucket


class Regression(unittest.TestCase):
    def test_idle_time_never_exceeds_capacity(self):
        now = [0]
        bucket = TokenBucket(CAPACITY, RATE, lambda: now[0])
        bucket.allow("dock")
        now[0] = 1000
        results = [bucket.allow("dock")[0] for _ in range(CAPACITY + 1)]
        self.assertEqual(results, [True] * CAPACITY + [False])
