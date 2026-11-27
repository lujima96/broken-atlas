def parse_line(line):
    fields = line.strip().split(",")
    if len(fields) != 2:
        raise ValueError("expected a name and charge")
    name, text = fields
    name = name.strip()
    if not name:
        raise ValueError("missing beacon name")
    charge = int(text)
    if charge < 0:
        raise ValueError("negative charge")
    return name, charge


def load_readings(lines):
    readings = {}
    invalid = 0
    for line in lines:
        if not line.strip():
            continue
        try:
            name, charge = parse_line(line)
        except ValueError:
            invalid += 1
            continue
        readings[name] = max(readings.get(name, charge), charge)
    return readings, invalid
