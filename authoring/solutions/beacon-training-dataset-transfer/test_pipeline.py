import unittest

from window_features import build_features


class LeakageTests(unittest.TestCase):
    def test_excludes_events_at_and_after_cutoff(self):
        events = [
            {"event_id": "before", "beacon": "East", "observed_at": "2026-05-01T10:59:59Z", "charge": 5},
            {"event_id": "at", "beacon": "East", "observed_at": "2026-05-01T11:00:00Z", "charge": 80},
            {"event_id": "after", "beacon": "East", "observed_at": "2026-05-01T11:00:01Z", "charge": 99},
        ]
        result = build_features(events, [{"beacon": "East", "cutoff": "2026-05-01T11:00:00Z"}])
        self.assertEqual(result, [{
            "beacon": "East", "cutoff": "2026-05-01T11:00:00Z",
            "count": 1, "mean_charge": "5.00", "std_charge": "0.00",
        }])


if __name__ == "__main__":
    unittest.main()
