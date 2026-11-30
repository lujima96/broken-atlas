def merge_rank_lists(keyword, dense, offset):
    from collections import defaultdict

    total = defaultdict(float)
    for results in (keyword, dense):
        for rank, doc_id in enumerate(results, 1):
            total[doc_id] += 1 / (offset + rank)
    return sorted(total, key=lambda doc_id: (-total[doc_id], doc_id))
