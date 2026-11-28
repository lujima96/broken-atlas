# Beacon Ledger Release

Beacon Ledger stores synthetic station readings in SQLite. It adds a station report,
liveness, readiness, and JSON request logs to the local Ledger Vault API.

## Local development

Run these commands from the project root with Python 3.12.

```sh
python -m unittest -v test_release release_contract
python api.py --db readings.sqlite3 --port 8000
```

From another terminal, exercise the running API and add a sample record.

```sh
python smoke.py http://127.0.0.1:8000
curl --fail --json '{"beacon":"West","charge":7}' http://127.0.0.1:8000/readings
curl --fail http://127.0.0.1:8000/stations
```

The development listener is for local testing. The Docker image runs Gunicorn.
To run Gunicorn without Docker on Linux or macOS, create an environment with
`python -m venv .venv`, activate it, install with
`python -m pip install -r requirements.txt`, and run
`gunicorn --bind 127.0.0.1:8000 --workers 1 server:app`.
Set `LEDGER_DB` to the desired database path before starting the server.

## Git and CI

Commit the project files in a repository you control. Check `git status` and
`git diff --cached` before committing. Use `git switch -c release-readiness`
for the change, then push that branch and open a pull request. Summarize
the schema transition, preserved rows, and recovery steps in the pull request.
The runtime database, virtual environment, and environment files belong outside
Git. The included workflow gates changes on tests, image build, and an HTTP
smoke check against the built container on GitHub Actions.

## Deploy the image

Run these commands on a Docker-capable workstation or a Linux host you control.

```sh
docker build -t beacon-ledger:v1 .
docker volume create beacon-ledger-data
docker run -d --name beacon-ledger --restart unless-stopped -p 127.0.0.1:8000:8000 -v beacon-ledger-data:/data beacon-ledger:v1
python smoke.py http://127.0.0.1:8000
docker logs beacon-ledger
```

Wait for the service to start before retrying the smoke check. The port is bound
to loopback. On a remote host, run the checks there or use an SSH local port
forward. Review the image tag, smoke output, and request logs as release evidence.
An internet-facing service would also need controlled ingress, TLS, and
authentication. The example uses a single instance with one SQLite file.

## Upgrade and recover

With the old service stopped, take a backup and test an upgrade on a copy first.
SQLite’s backup command, `sqlite3 readings.sqlite3 ".backup before-release.sqlite3"`,
preserves a consistent copy. To use a Ledger Vault file in Docker, place the copy
in the named volume as `/data/ledger.sqlite3` with owner UID and GID 10001.
For a local upgrade, pass the existing file directly via `--db`. Starting
the new app reads `PRAGMA user_version`, upgrades version zero to one in one
transaction, and preserves legacy IDs and measured charges. The startup fails
if it encounters a newer version. It never resets a database to make it start.

To check persistence, create a synthetic reading, then stop and remove the
container and run the same image against the same named volume. Verify the
reading is still present. Reserve removal of the volume for disposable test
data you intend to delete.

If a release fails, collect health results and logs, stop the new container,
remove the stopped container, and start the prior tagged image with the same
volume only if it supports the current schema. Otherwise restore the verified
backup to a separate volume and account for any writes accepted after that backup.
Check readiness and repeat the smoke test before putting the instance back in use.

## Verify and explain

`/live` should return 200 when the process is answering. While storage is
unavailable, `/ready` returns 503. Log lines contain the request method,
known route label, and response status. Readings appear in ID order.
`/stations` returns every known station in name order and counts readings
with a charge above zero. All readings still appear in the original endpoints.

For the portfolio walkthrough, show the preserved row after upgrading, the 503
during a controlled storage outage, and the recovered instance’s smoke result.
Explain how the left join keeps inactive stations in the report.
