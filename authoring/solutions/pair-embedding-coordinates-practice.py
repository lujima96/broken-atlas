def dot_product(left, right):
    if len(left) != len(right):
        return None
    return sum(a * b for a, b in zip(left, right))
