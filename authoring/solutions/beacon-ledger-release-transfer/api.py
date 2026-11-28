import argparse
import json
from http import HTTPStatus
import sqlite3

from store import add_reading, count_by_beacon, init_db, list_readings, station_counts, storage_ready

ROUTES = {"/live": "GET", "/ready": "GET", "/stations": "GET", "/summary": "GET", "/readings": "GET, POST"}


def respond(start_response, status, body, allow=None):
    data = json.dumps(body).encode("utf-8")
    headers = [("Content-Type", "application/json"), ("Content-Length", str(len(data)))]
    if allow:
        headers.append(("Allow", allow))
    start_response(f"{status} {HTTPStatus(status).phrase}", headers)
    return [data]


def read_json(environ):
    size = int(environ.get("CONTENT_LENGTH") or 0)
    if not 0 < size <= 65536:
        raise ValueError("invalid JSON body size")
    return json.loads(environ["wsgi.input"].read(size).decode("utf-8"))


def validate(payload):
    if not isinstance(payload, dict):
        raise ValueError("expected an object")
    beacon = payload.get("beacon")
    charge = payload.get("charge")
    if not isinstance(beacon, str) or not beacon.strip():
        raise ValueError("empty beacon")
    if type(charge) is not int or charge < 0:
        raise ValueError("invalid charge")
    return beacon.strip(), charge


def arrival(environ, db_path, method, path):
    allow = ROUTES.get(path)
    if allow is None:
        return 404, {"error": "not found"}, None
    if method not in allow.split(", "):
        return 405, {"error": "method not allowed"}, allow
    if path == "/live":
        return 200, {"status": "alive"}, None
    if path == "/ready":
        if storage_ready(db_path):
            return 200, {"status": "ready"}, None
        return 503, {"status": "unavailable"}, None
    if path == "/stations":
        return 200, {"stations": station_counts(db_path)}, None
    if path == "/summary":
        return 200, {"beacons": count_by_beacon(db_path)}, None
    if method == "GET":
        return 200, {"readings": list_readings(db_path)}, None
    try:
        beacon, charge = validate(read_json(environ))
    except ValueError:
        return 400, {"error": "invalid reading"}, None
    return 201, add_reading(db_path, beacon, charge), None


def make_app(db_path):
    init_db(db_path)

    def app(environ, start_response):
        method, path = environ["REQUEST_METHOD"], environ["PATH_INFO"]
        try:
            status, body, allow = arrival(environ, db_path, method, path)
        except sqlite3.DatabaseError:
            status, body, allow = 503, {"error": "storage unavailable"}, None
        event = {
            "method": method if method in {"GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"} else "OTHER",
            "route": path if path in ROUTES else "unknown",
            "status": status,
        }
        print(json.dumps(event), file=environ["wsgi.errors"])
        return respond(start_response, status, body, allow)

    return app


def main(argv=None):
    from wsgiref.simple_server import make_server

    parser = argparse.ArgumentParser(description="Run Beacon Ledger locally for development.")
    parser.add_argument("--db", default="readings.sqlite3")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    with make_server("127.0.0.1", args.port, make_app(args.db)) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
