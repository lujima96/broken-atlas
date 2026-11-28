def failed_checks(checks):
    return [name for name in ("tests", "image", "smoke") if checks.get(name) != "pass"]
