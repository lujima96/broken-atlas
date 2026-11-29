"""Bounded service measurements over recent prediction attempts."""

from collections import Counter, deque
from math import ceil
from threading import Lock


def nearest_rank(samples, fraction):
    if not samples:
        return None
    ordered = sorted(samples)
    return ordered[ceil(fraction * len(ordered)) - 1]


def brightness_window(values, reference, min_samples, threshold):
    if len(values) < min_samples:
        return {"status": "collecting", "observations": len(values),
                "mean": None, "change": None}
    mean = sum(values) / len(values)
    delta = abs(mean - reference)
    return {"status": "shifted" if delta >= threshold else "steady",
            "observations": len(values), "mean": mean, "change": delta}


class Telemetry:
    def __init__(self, window, min_samples, threshold, reference):
        self.rows = deque(maxlen=window)
        self.min_samples = min_samples
        self.threshold = threshold
        self.reference = reference
        self.lock = Lock()

    def record(self, status, elapsed_ms, brightness=None):
        with self.lock:
            self.rows.append((status, elapsed_ms, brightness if status == 200 else None))

    def snapshot(self):
        with self.lock:
            rows = list(self.rows)
        total = len(rows)
        statuses = Counter(str(status) for status, _, _ in rows)
        return {
            "requests": total,
            "status_counts": dict(statuses),
            "p95_ms": nearest_rank([elapsed for _, elapsed, _ in rows], .95),
            "client_error_rate": sum(count for key, count in statuses.items() if key.startswith("4")) / total if total else 0.,
            "server_error_rate": sum(count for key, count in statuses.items() if key.startswith("5")) / total if total else 0.,
            "drift": brightness_window([value for _, _, value in rows if value is not None],
                                       self.reference, self.min_samples, self.threshold),
        }
