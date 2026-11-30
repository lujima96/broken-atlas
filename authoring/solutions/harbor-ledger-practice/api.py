from contextlib import asynccontextmanager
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
