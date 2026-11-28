# Beacon Ledger API

Requires Python 3.10+ and uses SQLite and the Python standard library.

From this directory, start the service on your loopback interface.

```sh
python api.py --db readings.sqlite3 --port 8000
```

In a second terminal, create a reading, fetch it, and view the group counts.

```sh
curl -i -X POST http://127.0.0.1:8000/readings -H 'Content-Type: application/json' -d '{"beacon":"East","charge":3}'
curl -i http://127.0.0.1:8000/readings
curl -i http://127.0.0.1:8000/summary
```

A valid POST returns 201 and an assigned ID. Invalid data returns 400 without writing. GET returns readings in ID order. Unknown paths return 404 and unsupported methods return 405. Use the optional beacon query parameter to filter readings by an exact name. The database file retains readings across server restarts.

Run the integration tests in separate temporary databases.

```sh
python -m unittest -v
```

The server is intended for local development. A deployment would require a production server, authentication, and operational controls.
