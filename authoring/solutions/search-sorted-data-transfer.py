def count_in_range(values, low, high):
    if low > high:
        return 0

    def first(predicate):
        lo, hi = 0, len(values)
        while lo < hi:
            mid = (lo + hi) // 2
            if predicate(values[mid]):
                hi = mid
            else:
                lo = mid + 1
        return lo

    return first(lambda v: v > high) - first(lambda v: v >= low)
