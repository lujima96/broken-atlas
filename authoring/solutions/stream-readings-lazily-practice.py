def first_valid(values, limit):
    found = []
    if limit <= 0:
        return found
    for value in values:
        if value >= 0:
            found.append(value)
            if len(found) == limit:
                break
    return found
