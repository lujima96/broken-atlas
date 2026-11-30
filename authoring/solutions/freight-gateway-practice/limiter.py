import math


class TokenBucket:
    def __init__(self, capacity, rate, clock):
        if capacity < 1 or rate <= 0:
            raise ValueError("capacity and rate must be positive")
        self.capacity = capacity
        self.rate = rate
        self.clock = clock
        self.buckets = {}

    def allow(self, key):
        now = self.clock()
        tokens, last = self.buckets.get(key, (self.capacity, now))
        tokens = min(self.capacity, tokens + (now - last) * self.rate)
        if tokens >= 1:
            self.buckets[key] = (tokens - 1, now)
            return True, 0
        self.buckets[key] = (tokens, now)
        return False, math.ceil((1 - tokens) / self.rate)
