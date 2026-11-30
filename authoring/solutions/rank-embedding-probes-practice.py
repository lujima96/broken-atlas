def cosine_order(query, vectors):
    from math import sqrt

    def score(vector):
        norm = sqrt(sum(x * x for x in query) * sum(x * x for x in vector))
        return sum(a * b for a, b in zip(query, vector)) / norm if norm else 0.0

    return sorted(vectors, key=lambda doc_id: (-score(vectors[doc_id]), doc_id))
