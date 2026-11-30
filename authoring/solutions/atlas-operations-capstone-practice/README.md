# Atlas Operations Capstone

Use Python 3.12 and the supplied requirements in a fresh virtual environment.
Start the disposable PostgreSQL instance described in the Harbor project and
set ATLAS_TEST_DATABASE_URL. Never use a production DSN for the drill.

python -m pip install -r requirements.txt
python -m unittest -v contract_tests test_regression
python native_check.py --out run-report.json
python verify.py

Import run-report.json. The drill creates model.json from bundled synthetic
training rows and verifies local HTTP, database persistence, prediction parity,
retrieval, citations, and rollback. It cleans only its unique test owner. It
does not claim a remote deployment or a live provider evaluation.

For a local server configure DATABASE_URL and a random SERVICE_TOKEN:

python -m uvicorn app:from_env --factory --host 127.0.0.1 --port 8000

Default ATLAS_PROVIDER_MODE=replay uses one known labeled question and otherwise
abstains. It is a controlled test provider. To run a real provider, deliberately
set ATLAS_PROVIDER_MODE=live, OPENAI_API_KEY, and OPENAI_MODEL on the server.
Review provider budgets before sending requests. The citation validator checks
quotation integrity; humans still evaluate factual support.

## Docker and cloud exercise

Run native_check.py first to create model.json, then build the image:

docker build -t atlas-capstone:local .

Follow cloud-runbook.md to deploy this exact repository on a provider account
you control. Choose region, plan, and billing before provisioning. Configure
DATABASE_URL and SERVICE_TOKEN in the server environment. Keep provider mode
replay until you deliberately enable live requests. Readiness path is /ready.
After deployment, run against the operator-selected service origin:

python remote_smoke.py --url https://YOUR-SERVICE-HOST --revision YOUR-REVISION

That command is read-only and measures remote health/version only. Run the
authenticated end-to-end examples from walkthrough.md separately and record
their real outcomes. Preserve a known-good release and verify database schema
compatibility before rollback. Remove unwanted billable resources afterward.

Write your tested revision into settings.REVISION before building. Keep source
public only after reviewing it for credentials and private data; deployment and
repository publication remain deliberate operator steps. Interview evidence:
show a clean setup, one failed request, one model error, one supported citation,
and a detected/recovered regression. Time an independent threshold or filter
change with a new regression test. Course completion demonstrates skills and
does not guarantee employment.
