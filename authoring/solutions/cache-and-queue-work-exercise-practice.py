def fresh(entry, now):
    return entry is not None and now < entry[1]
