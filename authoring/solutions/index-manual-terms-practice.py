def make_postings(documents):
    from collections import defaultdict
    import re

    postings = defaultdict(set)
    for doc_id, text in documents.items():
        for term in re.findall(r"[a-z0-9]+", text.casefold()):
            postings[term].add(doc_id)
    return {term: sorted(ids) for term, ids in postings.items()}
