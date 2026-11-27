def dispatch(reports, quota):
    accepted = []
    used = 0
    for report in reports:
        size = report.get("size", 0)
        if not report.get("verified", False) or size <= 0:
            continue
        if used + size <= quota:
            accepted.append(report["id"])
            used += size
    return accepted
