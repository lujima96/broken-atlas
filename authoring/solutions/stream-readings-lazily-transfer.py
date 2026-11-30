def batches(values, size):
    result = []
    batch = []
    for value in values:
        batch.append(value)
        if len(batch) == size:
            result.append(batch)
            batch = []
    if batch:
        result.append(batch)
    return result
