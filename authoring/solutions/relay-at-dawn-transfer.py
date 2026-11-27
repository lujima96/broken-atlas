def dispatch_unique(reports, quota):
    accepted = []
    used = 0
    for report in reports:
        size = report.get("size", 0)
        report_id = report["id"]
        if report_id in accepted or not report.get("verified", False) or size <= 0:
            continue
        if used + size <= quota:
            accepted.append(report_id)
            used += size
    return accepted
