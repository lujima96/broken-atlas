import json
from pathlib import Path
from settings import VARIANT


def main():
    if not Path("run-report.json").is_file():
        raise ValueError("Run python native_check.py with disposable PostgreSQL and import run-report.json.")
    report=json.loads(Path("run-report.json").read_text())
    checks=report.get("checks",{})
    if report.get("format")!=1 or report.get("project")!="atlas-capstone" or report.get("variant")!=VARIANT or report.get("mode")!="native-local-replay" or set(checks)!=set(['model_parity', 'ready', 'unauthorized', 'stored', 'idempotency', 'served_prediction', 'cited_answer', 'unsupported_abstention', 'bad_artifact_rejected', 'regression_detected', 'rollback_scores', 'persistence', 'manifest']) or any(checks[k] is not True for k in checks) or report.get("events")!=["deploy","detect","rollback","verify"]:
        raise ValueError("The integrated evidence is missing or belongs to another build.")
    if report.get("cloud") is not None or report.get("provider_live") is not False:
        raise ValueError("This drill measures local replay; remote and live evidence belong in separate reports.")
    print("Atlas capstone evidence verified")


if __name__ == "__main__":
    main()
