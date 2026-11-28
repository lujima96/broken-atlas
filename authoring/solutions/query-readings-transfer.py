import sqlite3
from contextlib import closing

def counts_by_beacon(rows):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE readings (beacon TEXT, charge INTEGER)")
        db.executemany("INSERT INTO readings VALUES (?, ?)", rows)
        result = db.execute("SELECT beacon, COUNT(*) FROM readings GROUP BY beacon ORDER BY beacon")
        return [list(row) for row in result]
