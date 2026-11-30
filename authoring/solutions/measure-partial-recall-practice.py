def recall_for_query(expected, ranked, k):
    if not expected:
        return None
    return f"{len(set(expected) & set(ranked[:k])) / len(expected):.3f}"
