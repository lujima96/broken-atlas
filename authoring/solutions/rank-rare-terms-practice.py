def rank_terms(postings, total, terms):
    from collections import defaultdict
    from math import log

    scores = defaultdict(float)
    for term in sorted(set(terms)):
        matches = postings.get(term, [])
        if matches:
            weight = log((total + 1) / (len(matches) + 1)) + 1
            for doc_id in matches:
                scores[doc_id] += weight
    ordered = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    return [[doc_id, f"{score:.3f}"] for doc_id, score in ordered]
