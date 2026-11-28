import sqlite3
from contextlib import closing

def reading_count(charges):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE readings (charge INTEGER NOT NULL CHECK (charge >= 0))")
        for charge in charges:
            try:
                db.execute("INSERT INTO readings (charge) VALUES (?)", (charge,))
            except sqlite3.IntegrityError:
                continue
        return db.execute("SELECT COUNT(*) FROM readings").fetchone()[0]
