from typing import Any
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
