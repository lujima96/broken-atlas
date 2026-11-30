# Freight Gateway

Python 3.12, standard library only. From a fresh extraction run:

python verify.py
python -m unittest -v contract_tests test_regression

verify.py exercises four backend-scale building blocks with a fake clock, so
every run is deterministic: cursor pages over data/shipments.json, a token
bucket for two clients, a TTL cache with expiry and invalidation, and a job
queue with retries, a dead letter, and a duplicate delivery that is skipped.

These are in-process versions. In a multi-worker deployment the limiter,
cache, and queue need shared storage such as Redis or PostgreSQL; the
interfaces and tests here stay the same, and the walkthrough should say so.
