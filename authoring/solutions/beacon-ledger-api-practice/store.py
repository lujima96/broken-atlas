import sqlite3
from contextlib import closing


def init_db(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS readings (
                   id INTEGER PRIMARY KEY,
                   beacon TEXT NOT NULL CHECK (length(trim(beacon)) > 0),
                   charge INTEGER NOT NULL CHECK (charge >= 0)
               )"""
        )


def add_reading(path, beacon, charge):
    with closing(sqlite3.connect(path)) as db, db:
        cursor = db.execute("INSERT INTO readings (beacon, charge) VALUES (?, ?)", (beacon, charge))
        return {"id": cursor.lastrowid, "beacon": beacon, "charge": charge}


def list_readings(path, beacon=None):
    sql = "SELECT id, beacon, charge FROM readings"
    params = ()
    if beacon is not None:
        sql += " WHERE beacon = ?"
        params = (beacon,)
    with closing(sqlite3.connect(path)) as db:
        return [{"id": row[0], "beacon": row[1], "charge": row[2]}
                for row in db.execute(sql + " ORDER BY id", params)]


def count_by_beacon(path):
    with closing(sqlite3.connect(path)) as db:
        rows = db.execute("SELECT beacon, COUNT(*) FROM readings GROUP BY beacon ORDER BY beacon")
        return [{"beacon": row[0], "count": row[1]} for row in rows]
