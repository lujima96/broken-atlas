def pair_with_sum(values, target):
    first = {}
    for j, value in enumerate(values):
        need = target - value
        if need in first:
            return [first[need], j]
        if value not in first:
            first[value] = j
    return None
