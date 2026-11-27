def report_lines(latest, invalid_count):
    lines = []
    for name in sorted(latest):
        lines.append(f"{name}: {latest[name]}")
    lines.append(f"Invalid rows: {invalid_count}")
    return lines
