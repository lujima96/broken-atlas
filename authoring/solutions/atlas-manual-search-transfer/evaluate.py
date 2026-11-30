"""Compare retrieval methods, freeze a validation cutoff, and write a holdout report."""

import argparse
import csv
import json
from pathlib import Path

from corpus import load_manual, load_queries, load_vectors
import retrieval
import settings


def rankings_for(queries, index, vectors):
    methods = {"keywords": {}, "embeddings": {}}
    if settings.HYBRID:
        methods["hybrid"] = {}
    for query in queries:
        query_id = query["id"]
        lexical = retrieval.rank_keywords(index, query["text"])
        dense = retrieval.rank_embeddings(vectors["queries"][query_id], vectors["documents"])
        methods["keywords"][query_id] = lexical
        methods["embeddings"][query_id] = dense
        if settings.HYBRID:
            methods["hybrid"][query_id] = retrieval.fuse_rankings(lexical, dense)
    return methods


def search_report(output, k):
    if k < 1:
        raise ValueError("Choose a positive result count.")
    index = retrieval.build_keyword_index(load_manual())
    vectors = load_vectors()
    validation = load_queries("validation")
    validation_ranks = rankings_for(validation, index, vectors)
    cutoff = retrieval.select_cutoff(validation, validation_ranks["embeddings"])

    holdout = load_queries("holdout")
    holdout_ranks = rankings_for(holdout, index, vectors)
    gate = {
        "cutoff": cutoff,
        "validation": retrieval.evaluate_gate(validation, validation_ranks["embeddings"], cutoff, k),
        "holdout": retrieval.evaluate_gate(holdout, holdout_ranks["embeddings"], cutoff, k),
    }
    report = {
        "k": k,
        "documents": index[0],
        "validation_ids": [query["id"] for query in validation],
        "holdout_ids": [query["id"] for query in holdout],
        "methods": {name: retrieval.evaluate_rankings(holdout, ranks, k)
                    for name, ranks in holdout_ranks.items()},
        "embedding_gate": gate,
    }

    output.mkdir(parents=True)
    (output / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (output / "rankings.json").write_text(json.dumps({
        method: {key: value[:k] for key, value in ranks.items()} for method, ranks in holdout_ranks.items()
    }, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    with (output / "misses.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["method", "question_id", "question", "relevant_ids", "retrieved_ids",
                         "top_score", "reasons"])
        for method, ranks in holdout_ranks.items():
            for query in holdout:
                ranking = ranks[query["id"]]
                top = [doc_id for doc_id, _ in ranking[:k]]
                relevant = set(query["relevant"])
                score = ranking[0][1] if ranking else None
                reasons = []
                if relevant - set(top):
                    reasons.append("missing-relevant")
                if method == "embeddings":
                    accepted = score is not None and score >= cutoff
                    if relevant and not accepted:
                        reasons.append("abstained-answerable")
                    if not relevant and accepted:
                        reasons.append("accepted-unanswerable")
                if reasons:
                    writer.writerow([method, query["id"], query["text"], " ".join(sorted(relevant)),
                                     " ".join(top), score, " ".join(reasons)])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--k", type=int, default=3)
    args = parser.parse_args()
    search_report(args.out, args.k)
    print("Wrote rankings, held-out metrics, and retrieval misses.")


if __name__ == "__main__":
    main()
