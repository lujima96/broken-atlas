import argparse
import json
from http import HTTPStatus
from urllib.parse import parse_qs

from store import add_reading, count_by_beacon, init_db, list_readings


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


def make_app(db_path):
    init_db(db_path)

    def app(environ, start_response):
        method = environ["REQUEST_METHOD"]
        path = environ["PATH_INFO"]
        if path == "/summary":
            if method == "GET":
                return respond(start_response, 200, {"beacons": count_by_beacon(db_path)})
            return respond(start_response, 405, {"error": "method not allowed"}, "GET")
        if path != "/readings":
            return respond(start_response, 404, {"error": "not found"})
        if method == "GET":
            query = parse_qs(environ.get("QUERY_STRING", ""), keep_blank_values=True)
            beacon = query.get("beacon", [None])[0]
            return respond(start_response, 200, {"readings": list_readings(db_path, beacon)})
        if method != "POST":
            return respond(start_response, 405, {"error": "method not allowed"}, "GET, POST")
        try:
            beacon, charge = validate(read_json(environ))
        except ValueError:
            return respond(start_response, 400, {"error": "invalid reading"})
        row = add_reading(db_path, beacon, charge)
        return respond(start_response, 201, row)

    return app


def main(argv=None):
    from wsgiref.simple_server import make_server

    parser = argparse.ArgumentParser(description="Run the local Beacon Ledger API.")
    parser.add_argument("--db", default="readings.sqlite3")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    with make_server("127.0.0.1", args.port, make_app(args.db)) as server:
        print(f"Listening at http://127.0.0.1:{args.port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
