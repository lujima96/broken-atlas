"""Rank documents and evaluate search results for the field manual."""

from collections import defaultdict
from math import log, sqrt
import re

from corpus import document_text


def tokenize(text):
    return re.findall(r"[a-z0-9]+", text.casefold())


def build_keyword_index(documents):
    postings = defaultdict(set)
    for doc_id, document in documents.items():
        for token in tokenize(document_text(document)):
            postings[token].add(doc_id)
    return len(documents), dict(postings)


def rank_keywords(index, query):
    total, postings = index
    scores = defaultdict(float)
    for token in sorted(set(tokenize(query))):
        matches = postings.get(token, ())
        if matches:
            weight = log((total + 1) / (len(matches) + 1)) + 1
            for doc_id in matches:
                scores[doc_id] += weight
    return sorted(scores.items(), key=lambda row: (-row[1], row[0]))


def cosine(left, right):
    if len(left) != len(right):
        raise ValueError("Embedding vectors must have the same dimensions.")
    norm = sqrt(sum(value * value for value in left) * sum(value * value for value in right))
    if not norm:
        return 0.0
    return sum(a * b for a, b in zip(left, right)) / norm


def rank_embeddings(query, documents):
    scores = [(doc_id, cosine(query, vector)) for doc_id, vector in documents.items()]
    return sorted(scores, key=lambda row: (-row[1], row[0]))


def evaluate_rankings(queries, rankings, k):
    recall_sum = 0.0
    reciprocal_sum = 0.0
    count = 0
    for query in queries:
        relevant = set(query["relevant"])
        if not relevant:
            continue
        count += 1
        top = [doc_id for doc_id, _ in rankings[query["id"]][:k]]
        recall_sum += len(set(top) & relevant) / len(relevant)
        reciprocal_sum += next((1 / rank for rank, doc_id in enumerate(top, 1)
                                if doc_id in relevant), 0.)
    return {"answerable": count, "unanswerable": len(queries) - count,
            "recall_at_k": recall_sum / count if count else None,
            "mrr_at_k": reciprocal_sum / count if count else None}


def select_cutoff(validation, rankings):
    negatives = [query["id"] for query in validation if not query["relevant"]]
    if not negatives:
        raise ValueError("Use validation questions with no supporting passage.")
    scores = [rankings[query_id][0][1] for query_id in negatives if rankings[query_id]]
    for cutoff in [step / 100 for step in range(0, 101, 5)] + [1.01]:
        if all(score < cutoff for score in scores):
            return cutoff
    raise ValueError("Expected normalized similarity scores.")


def evaluate_gate(queries, rankings, cutoff, k):
    negatives = 0
    false_accepts = 0
    abstained = 0
    supported = 0
    for query in queries:
        ranking = rankings[query["id"]]
        relevant = set(query["relevant"])
        accepted = bool(ranking and ranking[0][1] >= cutoff)
        if not accepted:
            abstained += 1
        if not relevant:
            negatives += 1
            false_accepts += int(accepted)
        elif accepted and any(doc_id in relevant for doc_id, _ in ranking[:k]):
            supported += 1
    return {"unanswerable_accepted": false_accepts,
            "false_accept_rate": false_accepts / negatives if negatives else None,
            "abstained": abstained, "answerable_hits_after_gate": supported}


def fuse_rankings(keyword, dense):
    scores = defaultdict(float)
    for ranking in (keyword, dense):
        for position, (doc_id, _) in enumerate(ranking, 1):
            scores[doc_id] += 1 / (60 + position)
    return sorted(scores.items(), key=lambda row: (-row[1], row[0]))
