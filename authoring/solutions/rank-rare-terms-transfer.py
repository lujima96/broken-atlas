def require_every_term(postings, terms):
    if not terms:
        return []
    return sorted(set.intersection(*(set(postings.get(term, [])) for term in set(terms))))
