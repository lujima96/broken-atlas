from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from api import make_app
from release_contract import request


class ReadinessTests(unittest.TestCase):
    def test_storage_outage_does_not_break_liveness(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "readings.sqlite3"
            app = make_app(path)
            self.assertEqual(request(app, "/ready")[:2], (200, {"status": "ready"}))
            path.rename(path.with_suffix(".offline"))
            self.assertEqual(request(app, "/live")[:2], (200, {"status": "alive"}))
            self.assertEqual(request(app, "/ready")[:2], (503, {"status": "unavailable"}))
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
