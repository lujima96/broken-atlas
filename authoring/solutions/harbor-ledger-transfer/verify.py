import json
from pathlib import Path
from settings import MAX_CHARGE, VARIANT


def main():
    path = Path("run-report.json")
    if not path.is_file():
        raise ValueError("Run python native_check.py against disposable PostgreSQL, then import run-report.json.")
    report = json.loads(path.read_text())
    expected = ['live', 'ready', 'missing_token', 'wrong_token', 'create_zero', 'replay', 'conflict', 'ownership', 'strict_boolean', 'upper_boundary', 'extra_field', 'empty_station', 'restart_persistence', 'concurrent_unique', 'trimmed_station', 'invalid_no_write']
    if not isinstance(report,dict) or report.get("project") != "harbor" or report.get("format") != 1 or report.get("variant") != VARIANT or report.get("maximum") != MAX_CHARGE or report.get("database") != "PostgreSQL" or report.get("mode") != "native":
        raise ValueError("Wrong project, variant, or PostgreSQL evidence.")
    checks = report.get("checks")
    if not isinstance(checks,dict) or set(checks) != set(expected) or any(checks[k] is not True for k in expected):
        raise ValueError("The report must contain every successful native check.")
    print("Harbor evidence verified")


if __name__ == "__main__":
    main()
