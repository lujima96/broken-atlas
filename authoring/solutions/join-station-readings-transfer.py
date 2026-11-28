import sqlite3
from contextlib import closing


def strong_readings(stations, readings, minimum):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE stations (beacon TEXT PRIMARY KEY)")
        db.execute("CREATE TABLE readings (id INTEGER PRIMARY KEY, beacon TEXT, charge INTEGER)")
        db.executemany("INSERT INTO stations VALUES (?)", [(name,) for name in stations])
        db.executemany("INSERT INTO readings (beacon, charge) VALUES (?, ?)", readings)

        query = """SELECT s.beacon, COUNT(r.id)
                   FROM stations AS s LEFT JOIN readings AS r ON s.beacon = r.beacon AND r.charge >= ?
                   GROUP BY s.beacon ORDER BY s.beacon"""
        return [list(row) for row in db.execute(query, (minimum,))]
