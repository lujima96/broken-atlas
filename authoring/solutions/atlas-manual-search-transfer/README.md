# Atlas Field Manual Search

Compare keyword and embedding retrieval on the same original Atlas manual
and the same held-out questions. The benchmark uses standard Python 3.12.
It ships with real frozen vectors, so the benchmark needs no package
installation, API key, or model service.

## Run and reproduce

Extract the ZIP and open a terminal in it. Implement the functions in
`retrieval.py` in order: tokenization and keyword search, cosine and dense
ranking, then the evaluation metrics and the validation cutoff.
Add a regression in `test_retrieval.py` where one of two relevant passages
is retrieved. The result should be partial recall.

```sh
python -m unittest -v test_retrieval search_contract
python evaluate.py --out results
python lookup.py "Where is cartridge MC-41?"
```

Use a fresh output directory for each benchmark. The CLI writes
`report.json`, `rankings.json`, and `misses.csv`. Each method ranks the
same 19 passages on the same 12 holdout questions. A separate set of 12
validation questions sets the embedding cutoff. Choose the lowest grid
point (0 to 1 by 0.05, then 1.01) that rejects every validation question
without a supporting passage. A scored hit equal to the cutoff is accepted.
Keep that cutoff frozen on holdout, where false accepts can still occur.

`data/manual.json` and the two query sets were written for this chapter.
Some questions need two passages; questions with no support have an empty
relevance list. Compare mean Recall@3 and MRR@3 only across answerable
questions. Use the no-answer false-accept rate and accepted answerable hits
to evaluate the separate confidence gate. A similarity score is a
ranking signal. It is insufficient evidence for a generated answer.
This small benchmark provides examples for a project walkthrough.
It cannot estimate accuracy for a general manual or unseen domain.

## Inspect a result

Pick a held-out question from `misses.csv`. Compare its ranked passage IDs
with its actual supporting IDs. Explain a likely reason for the miss using
distinct words, paraphrasing, a misleading high score, or the evidence
missing from a passage. Describe a change you would check on separate
development questions before running a new held-out evaluation.

## Encode new text on CPU

The included helper encodes text with the pinned all-MiniLM-L6-v2 ONNX model
through masked mean pooling. Each 384-coordinate vector is separately
rescaled, rounded to signed bytes, and stored as base64. Cosine cancels a
positive row scale, so the byte vectors can be used directly. Rounding
introduces approximate scores. The benchmark uses the supplied snapshot to
keep the scores stable. Use one encoder revision and representation for
both the index and query vectors.

To regenerate vectors or encode a new question, use a Python 3.12 virtual
environment, install the optional dependencies and run the commands below.
The first encoder use downloads the public CPU model, roughly 90 MB,
and verifies the SHA-256 checksums. The cache is local to the project.

```sh
python -m pip install -r encoder_requirements.txt
python encode_vectors.py --rewrite-vectors
python lookup.py --method embeddings "How do I free a stuck tide gate?"
```

Model source and Apache 2.0 license
https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2

## Independent mission

Write the keyword and embedding rankers from the specification. Add reciprocal rank fusion
with constant 60 and 1-based rank. Sum contributions for each document across
the two complete lists. A document absent from one list gets no contribution
from it. Sort equal totals by document ID. Compare the third retrieval
method under the same holdout protocol. Keep the dense cutoff separate
because raw cosine scores and fusion totals use different scales.
