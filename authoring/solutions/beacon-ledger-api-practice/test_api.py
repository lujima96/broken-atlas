import io
import json
from pathlib import Path
import tempfile
import unittest
from wsgiref.util import setup_testing_defaults

from api import make_app


def request(app, method, path, body=None):
    payload = b"" if body is None else json.dumps(body).encode("utf-8")
    env = {}
    setup_testing_defaults(env)
    env.update(
        REQUEST_METHOD=method,
        PATH_INFO=path,
        CONTENT_LENGTH=str(len(payload)),
        CONTENT_TYPE="application/json",
        **{"wsgi.input": io.BytesIO(payload)},
    )
    result = []

    def start_response(status, headers):
        result.append(int(status.split()[0]))

    response_body = json.loads(b"".join(app(env, start_response)))
    return result[0], response_body


class ServiceTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = str(Path(directory.name) / "test.sqlite3")
        self.app = make_app(self.path)

    def test_boolean_charge_is_rejected(self):
        status, _ = request(self.app, "POST", "/readings", {"beacon": "East", "charge": True})
        self.assertEqual(status, 400)
        self.assertEqual(request(self.app, "GET", "/readings"), (200, {"readings": []}))

    def test_valid_reading_survives_reopen(self):
        status, row = request(self.app, "POST", "/readings", {"beacon": "East", "charge": 0})
        self.assertEqual(status, 201)
        reopened = make_app(self.path)
        self.assertEqual(request(reopened, "GET", "/readings"), (200, {"readings": [row]}))
