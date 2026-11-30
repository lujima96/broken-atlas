"""Check the incident evidence collected over local HTTP."""

import json
from math import isclose, isfinite
from pathlib import Path
import re

import settings


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value, low=0., high=None):
    return type(value) in (int, float) and isfinite(value) and value >= low and (
        high is None or value <= high
    )


def read_report():
    path = Path("run-report.json")
    require(path.is_file(), "Run the local incident drill, then import results/run-report.json.")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError("Import the original JSON emitted by the drill.") from error
    require(isinstance(data, dict), "Use the JSON object emitted by the drill.")
    return data


def review_inputs(report):
    require(report.get("independent_build") == 1, "Run the current independent build ZIP and import its new report.")
    expected = {"window": settings.WINDOW, "min_samples": settings.MIN_SAMPLES,
                "threshold": settings.THRESHOLD, "normalizer": settings.CANDIDATE_NORMALIZER}
    require(report.get("format") == 1 and report.get("scenario") == settings.SCENARIO
            and report.get("configuration") == expected, "The report is for a different incident configuration.")
    digest = report.get("checkpoint_sha256")
    require(isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest)
            and report.get("local_checks") == 7, "Run all seven local checks with the Loom checkpoint.")
    require(report.get("empty") == {"live": 200, "ready": 503},
            "Show that the service is live but unavailable for predictions before loading a release.")
    require(report.get("bad_requests") == [400, 415],
            "Record both malformed JSON-field and incorrect content-type responses.")
    require(report.get("failed_artifact_preserved_pointer") is True,
            "Reject the damaged artifact without changing the active pointer.")
    require(number(report.get("starter_canary_max_delta"), high=1e-6),
            "Stable predictions must reproduce the original checkpoint scores on the same probe.")


def review_traffic(report):
    reference = report.get("reference")
    require(number(reference, high=1.) and report.get("collecting") == "collecting",
            "Record a bounded baseline and wait for enough valid observations before classifying a window.")
    ordinary = settings.MIN_SAMPLES + 2
    for key, count, failures, status in [
        ("ordinary", ordinary, {"400": 1, "415": 1}, "steady"),
        ("shifted", settings.WINDOW, {}, "shifted"),
    ]:
        row = report.get(key)
        total = count + sum(failures.values())
        require(isinstance(row, dict) and row.get("version") == "stable"
                and row.get("requests") == total and row.get("status_counts") == {"200": count, **failures}
                and number(row.get("p95_ms")), f"Record version, status counts, and finite p95 for the {key} window.")
        client_rate = row.get("client_error_rate")
        require(number(client_rate, high=1.) and isclose(client_rate, sum(failures.values()) / total)
                and row.get("server_error_rate") == 0., f"Calculate separate client and server error rates for {key}.")
        drift = row.get("drift")
        require(isinstance(drift, dict) and drift.get("observations") == count
                and number(drift.get("mean"), high=1.) and number(drift.get("change"), high=1.),
                f"Use only successful raw inputs in the {key} brightness window.")
        delta = abs(drift["mean"] - reference)
        require(drift.get("status") == status and isclose(drift["change"], delta)
                and (delta >= settings.THRESHOLD) == (status == "shifted"),
                f"The {key} alert must agree with the recorded baseline and threshold.")


def review_release(report):
    trial = report.get("candidate")
    require(isinstance(trial, dict) and trial.get("ready") == 200 and trial.get("version") == "candidate"
            and trial.get("pointer") == {"current": "candidate", "previous": "stable"}
            and number(trial.get("canary_delta"), 0.) and trial["canary_delta"] > 1e-5,
            "Show that a ready candidate can still fail the same-input canary.")
    recovered = report.get("rollback")
    require(isinstance(recovered, dict) and recovered.get("ready") == 200 and recovered.get("version") == "stable"
            and recovered.get("pointer") == {"current": "stable", "previous": None}
            and number(recovered.get("canary_delta"), high=1e-6),
            "Restart on the saved stable release and prove its original scores returned.")


if __name__ == "__main__":
    report = read_report()
    review_inputs(report)
    review_traffic(report)
    review_release(report)
    for name in ("ordinary", "shifted"):
        row = report[name]
        print(f"{name}: {row['drift']['status']}, p95 {row['p95_ms']:.3f} ms, client errors {row['client_error_rate']:.1%}")
    print(f"Canary caught candidate score drift. Restarted on {report['rollback']['version']}.")
