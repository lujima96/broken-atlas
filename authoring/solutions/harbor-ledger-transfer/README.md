# Harbor Ledger

Use Python 3.12. Create and activate a virtual environment, then run:

python -m pip install -r requirements.txt
python -m unittest -v contract_tests test_regression
python verify.py
python -m pytest -q native_tests.py
python -m ruff check policy.py store.py api.py
python -m mypy --ignore-missing-imports policy.py store.py api.py

Start disposable PostgreSQL in another terminal (choose a fresh local password):

docker run --rm --name atlas-harbor-db -e POSTGRES_PASSWORD -p 127.0.0.1:55432:5432 postgres:16

Set POSTGRES_PASSWORD in that terminal before running Docker. In the test
terminal set ATLAS_TEST_DATABASE_URL to the disposable database DSN and run:

python native_check.py --out run-report.json

This creates only the atlas_harbor_readings table and cleans its unique test
owners. Never use a production DSN. Import run-report.json into the course.
The report contains statuses, not credentials or raw request bodies.

For the service set DATABASE_URL and a random SERVICE_TOKEN (at least 16 chars):

python -m uvicorn api:from_env --factory --host 127.0.0.1 --port 8000

Record one rejected request and one replay. Demonstrate a fresh app reading the
same row. The independent variant lowers the allowed maximum to 500.

Sources checked 2026-11-30:
- https://fastapi.tiangolo.com/async/
- https://fastapi.tiangolo.com/tutorial/security/first-steps/
- https://www.psycopg.org/psycopg3/docs/advanced/async.html
- https://docs.pytest.org/en/stable/how-to/fixtures.html

Write a release note with your revision, verification commands, a failed case,
and the schema recovery plan. A bearer token is a small-service credential,
not a complete account-management system.
