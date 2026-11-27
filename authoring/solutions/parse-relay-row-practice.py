def parse_reading(line):
    fields = line.split(",")
    if len(fields) != 2:
        return None
    name, value = fields
    name = name.strip()
    if not name:
        return None
    try:
        charge = int(value)
    except ValueError:
        return None
    if charge < 0:
        return None
    return {"beacon": name, "charge": charge}
