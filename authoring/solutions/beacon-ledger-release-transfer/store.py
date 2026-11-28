from contextlib import closing
from pathlib import Path
import sqlite3

DEFAULT_STATIONS = ("East", "West")
SCHEMA_VERSION = 1


def open_db(path, mode):
    return sqlite3.connect(f"{Path(path).resolve().as_uri()}?mode={mode}", uri=True)


def init_db(path):
    with closing(open_db(path, "rwc")) as db, db:
        db.execute("BEGIN IMMEDIATE")
        version, = db.execute("PRAGMA user_version").fetchone()
        if version == SCHEMA_VERSION:
            return
        if version != 0:
            raise RuntimeError(f"unsupported schema version {version}")
        db.execute(
            """CREATE TABLE IF NOT EXISTS readings (
                   id INTEGER PRIMARY KEY,
                   beacon TEXT NOT NULL CHECK (length(trim(beacon)) > 0),
                   charge INTEGER NOT NULL CHECK (charge >= 0)
               )"""
        )
        db.execute("CREATE TABLE stations (beacon TEXT PRIMARY KEY)")
        db.executemany("INSERT INTO stations VALUES (?)", [(name,) for name in DEFAULT_STATIONS])
        db.execute("INSERT OR IGNORE INTO stations SELECT DISTINCT beacon FROM readings")
        db.execute("CREATE INDEX readings_by_beacon ON readings (beacon)")
        db.execute("PRAGMA user_version = 1")


def storage_ready(path):
    try:
        with closing(open_db(path, "ro")) as db:
            if db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
                return False
            db.execute("SELECT beacon FROM stations LIMIT 1").fetchone()
            db.execute("SELECT charge FROM readings LIMIT 1").fetchone()
    except sqlite3.DatabaseError:
        return False
    return True


def add_reading(path, beacon, charge):
    with closing(open_db(path, "rw")) as db, db:
        db.execute("INSERT OR IGNORE INTO stations (beacon) VALUES (?)", (beacon,))
        cursor = db.execute("INSERT INTO readings (beacon, charge) VALUES (?, ?)", (beacon, charge))
        return {"id": cursor.lastrowid, "beacon": beacon, "charge": charge}


def list_readings(path):
    with closing(open_db(path, "ro")) as db:
        return [{"id": row[0], "beacon": row[1], "charge": row[2]}
                for row in db.execute("SELECT id, beacon, charge FROM readings ORDER BY id")]


def count_by_beacon(path):
    with closing(open_db(path, "ro")) as db:
        rows = db.execute("SELECT beacon, COUNT(*) FROM readings GROUP BY beacon ORDER BY beacon")
        return [{"beacon": name, "count": count} for name, count in rows]


def station_counts(path):
    with closing(open_db(path, "ro")) as db:
        rows = db.execute(
            """SELECT stations.beacon, COUNT(readings.id)
               FROM stations LEFT JOIN readings ON stations.beacon = readings.beacon AND readings.charge > 0
               GROUP BY stations.beacon ORDER BY stations.beacon"""
        )
        return [{"beacon": name, "count": count} for name, count in rows]
