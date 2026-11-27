def commission_signal(start_text, readings, sealed):
    total = int(start_text)
    for reading in readings:
        if reading != 0:
            total += reading
    if sealed:
        return "sealed"
    return "silent" if total < 2 else "ready"
