def parse_switch(line):
    fields = line.split("|")
    if len(fields) != 2:
        return None
    beacon, state = (field.strip() for field in fields)
    if not beacon or state not in ("on", "off"):
        return None
    return {"beacon": beacon, "online": state == "on"}
