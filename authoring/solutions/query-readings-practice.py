import sqlite3
from contextlib import closing

def charges_for(rows, beacon):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE readings (id INTEGER PRIMARY KEY, beacon TEXT, charge INTEGER)")
        db.executemany("INSERT INTO readings (beacon, charge) VALUES (?, ?)", rows)
        rows = db.execute("SELECT charge FROM readings WHERE beacon = ? ORDER BY id", (beacon,))
        return [row[0] for row in rows]
