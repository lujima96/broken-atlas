# Release the Loom Classifier

Serve your selected Loom Foundry model with a versioned local HTTP contract.
Measure a real loopback service, detect a synthetic change in incoming pixel
brightness, and recover when a release changes the model's scores.
The synthetic traffic is an incident fixture with no accuracy labels.

## Setup and implement

Use Python 3.12. Extract this ZIP and open a terminal in the project folder.
Create an environment with `python -m venv .venv`, then activate it with
`source .venv/bin/activate` or `.venv\Scripts\Activate.ps1` on Windows.

```sh
python -m pip install -r requirements.txt
```

The Linux and Windows x86-64 pins use CPU PyTorch. On Apple Silicon, use
`python -m pip install numpy==2.2.6 torch==2.8.0`. Copy the
`mlp.pt` selected in your completed Loom Foundry run into this folder or
pass its existing path with `--weights`. If you changed how your previous
`build_model` names its layers, copy its implementation from your Loom
Foundry `model.py` into `loom_model.py`. The saved state and the builder
must agree. The drill needs no additional image download.

Implement request validation and prediction in `signal_api.py`,
measurement in `telemetry.py`, and activation and rollback in
`releases.py`. The provided tests exercise a fresh service, the serialized
checkpoint, malformed bodies, metrics, and an invalid release. Set the
terminal's working directory to this project. Run these after editing:

```sh
python -m unittest -v test_service
python run_incident.py --weights mlp.pt --out results
```

Use a new output directory for each drill. Inspect
`results/run-report.json` for the stable prediction probe, actual p95
in milliseconds, client error rates, alert state, candidate score delta,
and the rollback result. Import that JSON file in the course.
The measured times depend on your machine and are scoped to this local drill.

## Inspect and operate the service

The drill leaves `results/releases/active.json` pointing to `stable`.
Read the `reference` field in the report. For manual exercises, substitute
the reported value for the baseline in the example below.

```sh
python server.py --registry results/releases --baseline 0.245
curl http://127.0.0.1:8000/healthz
curl http://127.0.0.1:8000/readyz
curl http://127.0.0.1:8000/metrics
python probe_service.py
```

Use a second terminal for the curl commands. Alternatively serve the same
registry through the supplied Docker build on Linux x86-64:

```sh
docker build -t loom-classifier .
docker run --rm --user "$(id -u):$(id -g)" -p 127.0.0.1:8000:8000 \
  -v "$(pwd)/results/releases:/releases:ro" loom-classifier --registry /releases --baseline 0.245
```

On a stopped service, use the below operator commands one at a time.
Restart after changing the pointer. Check readiness and repeat the same
prediction probe after each restart. The report script performs these
checks over HTTP. Inspect the pointer to see the rollback clear the failed
candidate from the available rollback history.

```sh
python manage_release.py --registry results/releases show
python manage_release.py --registry results/releases activate candidate
python manage_release.py --registry results/releases rollback
```

This project binds to loopback by default and keeps release changes in the
operator CLI. Use only the previous project’s trusted checkpoint. Its digest
checks that loaded bytes match the manifest. For a public service, discuss
what you would add for authenticated access, secrets and environment
configuration, request deadlines, and centralized monitoring.

## Independent drill

The scenario uses a smaller brightness shift, a 16-request window, at least
8 successful observations, and a 0.12 alert threshold. The failed candidate
halves the normalized input. Keep your original report and explain how quickly
each monitor can alert and where the smaller window might overreact.
Run your monitoring tests with both sets of constants.
