def mean_ranking_scores(rows, k):
    recall_sum = reciprocal_sum = 0
    answerable = 0
    for expected, ranking in rows:
        if not expected:
            continue
        answerable += 1
        relevant = set(expected)
        top = ranking[:k]
        recall_sum += len(relevant & set(top)) / len(relevant)
        reciprocal_sum += next((1 / r for r, key in enumerate(top, 1) if key in relevant), 0)
    if not answerable:
        return [None, None]
    return [f"{value / answerable:.3f}" for value in (recall_sum, reciprocal_sum)]
