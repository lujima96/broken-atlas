"""The typed service project and its local PostgreSQL verification harness."""
from textwrap import dedent


POLICY = '''def validate_reading(value, maximum):
    if not isinstance(value, dict) or set(value) != {"station", "charge"}:
        return None
    station, charge = value["station"], value["charge"]
    if not isinstance(station, str) or not 1 <= len(station.strip()) <= 40:
        return None
    if type(charge) is not int or not 0 <= charge <= maximum:
        return None
    return {"station": station.strip(), "charge": charge}


def write_decision(previous, payload):
    if previous is None:
        return "created"
    return "replay" if previous == payload else "conflict"
'''

STORE = '''from typing import Any
import psycopg
from psycopg.rows import dict_row


class Store:
    def __init__(self, dsn: str):
        self.dsn = dsn

    async def connection(self) -> Any:
        return await psycopg.AsyncConnection.connect(self.dsn, row_factory=dict_row, connect_timeout=3)

    async def initialize(self) -> None:
        async with await self.connection() as conn:
            await conn.execute("""CREATE TABLE IF NOT EXISTS atlas_harbor_readings (
                id BIGSERIAL PRIMARY KEY, owner TEXT NOT NULL, request_key TEXT NOT NULL,
                station TEXT NOT NULL, charge INTEGER NOT NULL CHECK(charge BETWEEN 0 AND 1000),
                UNIQUE(owner, request_key))""")

    async def ready(self) -> bool:
        try:
            async with await self.connection() as conn:
                await conn.execute("SELECT id, owner, request_key, station, charge FROM atlas_harbor_readings LIMIT 0")
            return True
        except psycopg.Error:
            return False

    async def put(self, owner: str, key: str, station: str, charge: int) -> tuple[dict[str, Any], bool]:
        async with await self.connection() as conn:
            cursor = await conn.execute("""INSERT INTO atlas_harbor_readings(owner, request_key, station, charge)
                VALUES (%s,%s,%s,%s) ON CONFLICT(owner,request_key) DO NOTHING
                RETURNING id,owner,station,charge""", (owner, key, station, charge))
            row = await cursor.fetchone()
            if row is not None:
                return dict(row), True
            cursor = await conn.execute("SELECT id,owner,station,charge FROM atlas_harbor_readings WHERE owner=%s AND request_key=%s", (owner, key))
            row = await cursor.fetchone()
            if row is None:
                raise RuntimeError("idempotency row disappeared")
            return dict(row), False

    async def get(self, id: int) -> dict[str, Any] | None:
        async with await self.connection() as conn:
            cursor = await conn.execute("SELECT id,owner,station,charge FROM atlas_harbor_readings WHERE id=%s", (id,))
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def cleanup(self, owner: str) -> None:
        async with await self.connection() as conn:
            await conn.execute("DELETE FROM atlas_harbor_readings WHERE owner=%s", (owner,))
'''

API = '''from contextlib import asynccontextmanager
import os
import secrets
from typing import Any
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator
import psycopg
from policy import validate_reading, write_decision
from settings import MAX_CHARGE
from store import Store


class Reading(BaseModel):
    model_config = ConfigDict(extra="forbid")
    station: str = Field(min_length=1, max_length=40)
    charge: StrictInt = Field(ge=0, le=1000)

    @field_validator("station", mode="before")
    @classmethod
    def strip_station(cls, value: Any) -> Any:
        return value.strip() if isinstance(value, str) else value


def create_app(dsn: str, tokens: dict[str, str]) -> FastAPI:
    if not dsn or not tokens or any(len(token) < 16 for token in tokens):
        raise ValueError("Configure DATABASE_URL and a SERVICE_TOKEN of at least 16 characters")
    store = Store(dsn)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        await store.initialize()
        yield

    app = FastAPI(lifespan=lifespan)
    scheme = HTTPBearer(auto_error=False)

    def identity(credential: HTTPAuthorizationCredentials | None = Depends(scheme)) -> str:
        if credential and credential.scheme.lower() == "bearer":
            for token, owner in tokens.items():
                if secrets.compare_digest(token, credential.credentials):
                    return owner
        raise HTTPException(401, "authentication required", headers={"WWW-Authenticate": "Bearer"})

    @app.exception_handler(psycopg.Error)
    async def unavailable(request: Any, error: psycopg.Error) -> JSONResponse:
        return JSONResponse(status_code=503, content={"detail": "storage unavailable"})

    @app.get("/live")
    async def live() -> dict[str, bool]:
        return {"live": True}

    @app.get("/ready")
    async def ready() -> JSONResponse:
        ok = await store.ready()
        return JSONResponse(status_code=200 if ok else 503, content={"ready": ok})

    @app.post("/readings")
    async def add(body: Reading, owner: str = Depends(identity),
                  request_key: str = Header(alias="Idempotency-Key", min_length=1, max_length=64, pattern="^[A-Za-z0-9_-]+$")) -> JSONResponse:
        payload = validate_reading(body.model_dump(), MAX_CHARGE)
        if payload is None:
            raise HTTPException(422, "invalid reading")
        row, created = await store.put(owner, request_key, payload["station"], payload["charge"])
        previous = None if created else {"station": row["station"], "charge": row["charge"]}
        decision = write_decision(previous, payload)
        if decision == "conflict":
            raise HTTPException(409, "idempotency conflict")
        return JSONResponse(status_code=201 if created else 200,
                            content={key: row[key] for key in ["id", "station", "charge"]})

    @app.get("/readings/{id}")
    async def get(id: int, owner: str = Depends(identity)) -> dict[str, Any]:
        row = await store.get(id)
        if row is None:
            raise HTTPException(404, "reading not found")
        if row["owner"] != owner:
            raise HTTPException(403, "reading belongs to another operator")
        return {key: row[key] for key in ["id", "station", "charge"]}

    return app


def from_env() -> FastAPI:
    return create_app(os.environ["DATABASE_URL"], {os.environ["SERVICE_TOKEN"]: "operator"})
'''

NATIVE = '''"""Run against a disposable PostgreSQL database; never writes production data."""
import argparse
import asyncio
import json
import os
import secrets
from pathlib import Path
from fastapi.testclient import TestClient
from api import create_app
from store import Store
from settings import MAX_CHARGE, VARIANT


def verify():
    dsn = os.environ["ATLAS_TEST_DATABASE_URL"]
    owner = "atlas_test_" + secrets.token_hex(8)
    other = owner + "_other"
    token, other_token = secrets.token_hex(24), secrets.token_hex(24)
    tokens = {token: owner, other_token: other}
    headers = {"Authorization": "Bearer " + token, "Idempotency-Key": "first"}
    checks = {}
    try:
        with TestClient(create_app(dsn, tokens)) as client:
            checks["live"] = client.get("/live").status_code == 200
            checks["ready"] = client.get("/ready").status_code == 200
            denied = client.get("/readings/1")
            checks["missing_token"] = denied.status_code == 401 and denied.headers.get("www-authenticate") == "Bearer"
            checks["wrong_token"] = client.get("/readings/1", headers={"Authorization": "Bearer " + "x"*20}).status_code == 401
            body = {"station": "north", "charge": 0}
            first = client.post("/readings", json=body, headers=headers)
            assert first.status_code == 201, first.text
            id = first.json()["id"]
            checks["create_zero"] = first.json() == {"id": id, **body}
            retry = client.post("/readings", json=body, headers=headers)
            checks["replay"] = retry.status_code == 200 and retry.json() == first.json()
            trimmed = client.post("/readings", json={**body, "station":"  north  "}, headers=headers)
            checks["trimmed_station"] = trimmed.status_code == 200 and trimmed.json() == first.json()
            checks["conflict"] = client.post("/readings", json={**body, "charge": 1}, headers=headers).status_code == 409
            checks["ownership"] = client.get(f"/readings/{id}", headers={"Authorization": "Bearer " + other_token}).status_code == 403
            checks["strict_boolean"] = client.post("/readings", json={**body, "charge": True}, headers=headers).status_code == 422
            checks["upper_boundary"] = client.post("/readings", json={**body, "charge": MAX_CHARGE+1}, headers=headers).status_code == 422
            checks["extra_field"] = client.post("/readings", json={**body, "owner": other}, headers=headers).status_code == 422
            checks["empty_station"] = client.post("/readings", json={**body, "station": " "}, headers=headers).status_code == 422
        async def owner_count():
            async with await Store(dsn).connection() as conn:
                cursor = await conn.execute("SELECT COUNT(*) AS count FROM atlas_harbor_readings WHERE owner=%s", (owner,))
                return (await cursor.fetchone())["count"]
        checks["invalid_no_write"] = asyncio.run(owner_count()) == 1
        with TestClient(create_app(dsn, tokens)) as restarted:
            result = restarted.get(f"/readings/{id}", headers=headers)
            checks["restart_persistence"] = result.status_code == 200 and result.json() == first.json()

        async def concurrent():
            store = Store(dsn)
            rows = await asyncio.gather(*[store.put(owner, "concurrent", "north", 4) for _ in range(2)])
            return rows[0][0]["id"] == rows[1][0]["id"] and sum(created for _, created in rows) == 1
        checks["concurrent_unique"] = asyncio.run(concurrent())
        assert all(checks.values()), checks
        return {"format": 1, "project": "harbor", "variant": VARIANT, "maximum": MAX_CHARGE,
                "database": "PostgreSQL", "mode": "native", "checks": checks}
    finally:
        asyncio.run(Store(dsn).cleanup(owner))
        asyncio.run(Store(dsn).cleanup(other))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="run-report.json")
    args = parser.parse_args()
    report = verify()
    Path(args.out).write_text(json.dumps(report, indent=2) + "\\n")
    print("PostgreSQL and HTTP checks passed")
'''

CONTRACT = '''import unittest
from policy import validate_reading, write_decision
from settings import MAX_CHARGE


class PolicyContract(unittest.TestCase):
    def test_strict_boundary(self):
        self.assertEqual(validate_reading({"station":" n ","charge":0}, MAX_CHARGE), {"station":"n","charge":0})
        for invalid in [{"station":"n","charge":True}, {"station":" ","charge":0}, {"station":"n","charge":MAX_CHARGE+1}, {"station":"n","charge":0,"owner":"x"}]:
            self.assertIsNone(validate_reading(invalid, MAX_CHARGE))

    def test_idempotency(self):
        self.assertEqual(write_decision(None, {"charge":0}), "created")
        self.assertEqual(write_decision({"charge":0}, {"charge":0}), "replay")
        self.assertEqual(write_decision({"charge":0}, {"charge":1}), "conflict")
'''

REGRESSION = '''import unittest
from policy import validate_reading
from settings import MAX_CHARGE


class Regression(unittest.TestCase):
    def test_boolean_is_not_a_measurement(self):
        self.assertIsNone(validate_reading({"station":"north","charge":True}, MAX_CHARGE))
'''

REPORT_CHECKS = ['live', 'ready', 'missing_token', 'wrong_token', 'create_zero', 'replay', 'conflict',
                 'ownership', 'strict_boolean', 'upper_boundary', 'extra_field', 'empty_station',
                 'restart_persistence', 'concurrent_unique', 'trimmed_station', 'invalid_no_write']


def project(variant):
    maximum = 500 if variant == 'transfer' else 1000
    review = f'''import json
from pathlib import Path
from settings import MAX_CHARGE, VARIANT


def main():
    path = Path("run-report.json")
    if not path.is_file():
        raise ValueError("Run python native_check.py against disposable PostgreSQL, then import run-report.json.")
    report = json.loads(path.read_text())
    expected = {REPORT_CHECKS!r}
    if not isinstance(report,dict) or report.get("project") != "harbor" or report.get("format") != 1 or report.get("variant") != VARIANT or report.get("maximum") != MAX_CHARGE or report.get("database") != "PostgreSQL" or report.get("mode") != "native":
        raise ValueError("Wrong project, variant, or PostgreSQL evidence.")
    checks = report.get("checks")
    if not isinstance(checks,dict) or set(checks) != set(expected) or any(checks[k] is not True for k in expected):
        raise ValueError("The report must contain every successful native check.")
    print("Harbor evidence verified")


if __name__ == "__main__":
    main()
'''
    spec = f'''# Harbor build contract

Implement policy.py, store.py, and api.py. policy.validate_reading(value, maximum)
returns a stripped {{station, charge}} object or None. Accept exactly the two
keys, a nonempty station of at most 40 characters, and an actual integer charge
from zero through maximum. write_decision(previous, payload) returns created,
replay, or conflict; previous=None represents an absent write.

Store(dsn) exposes async initialize(), ready(), put(owner,key,station,charge),
get(id), and cleanup(owner). put returns (row, created); row contains id, owner,
station, charge. PostgreSQL must enforce UNIQUE(owner, request_key). Equal
concurrent inserts return one ID. Never overwrite content for a reused key.

api.create_app(dsn, tokens) returns FastAPI; tokens maps bearer secrets to owners.
Reject empty settings and secrets shorter than 16 characters. /live returns 200;
/ready returns 200 or 503. POST /readings accepts an Idempotency-Key header and
strict JSON, returns 201 on create, 200 on equal replay, 409 on conflict, 422 on
invalid data. Missing/wrong credentials return 401 with WWW-Authenticate: Bearer.
GET /readings/{{id}} returns a public {{id,station,charge}} object, 404 if absent,
403 if owned by another caller. Database errors return a public 503. An async
lifespan initializes the schema. from_env() reads DATABASE_URL and SERVICE_TOKEN.
Maximum charge for this build is {maximum}. Do not weaken native_check.py.

Write test_regression.py so its suite passes and catches a Boolean accepted as
an integer. Native checks need a disposable PostgreSQL database; use
ATLAS_TEST_DATABASE_URL. The browser reviews consistency, not private attestation.
'''
    readme = '''# Harbor Ledger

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
'''
    native_test = '''from native_check import verify


def test_postgresql_http_contract():
    report = verify()
    assert all(report["checks"].values())
'''
    return dict(core={'policy.py': POLICY, 'store.py': STORE, 'api.py': API},
        assets={'settings.py': f'MAX_CHARGE = {maximum}\nVARIANT = {variant!r}\n',
                'contract_tests.py': CONTRACT, 'native_check.py': NATIVE, 'native_tests.py': native_test,
                'requirements.txt': 'fastapi==0.165.0\npydantic==2.14.4\nhttpx==0.28.1\npsycopg[binary]==3.2.1\nuvicorn==0.30.6\npytest==8.3.5\nruff==0.11.13\nmypy==1.15.0\n',
                '.gitignore': '.venv/\n.env\n__pycache__/\nrun-report.json\n.pytest_cache/\n.mypy_cache/\n.ruff_cache/\n',
                'build-contract.md': spec},
        readme=readme, regression=REGRESSION, runner=review,
        defect={'policy.py': POLICY.replace('type(charge) is not int', 'not isinstance(charge, int)')},
        report={'format': 1, 'project': 'harbor', 'variant': variant, 'maximum': maximum,
                'database': 'PostgreSQL', 'mode': 'native', 'checks': dict.fromkeys(REPORT_CHECKS, True)},
        output='Harbor evidence verified\n', command='python native_check.py --out run-report.json')
