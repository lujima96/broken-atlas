def batch_ids(ids, size):
    return [ids[start:start + size] for start in range(0, len(ids), size)]
