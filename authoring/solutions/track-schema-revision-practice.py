def run_upgrade(names, startups):
    import sqlite3
    from contextlib import closing

    with closing(sqlite3.connect(":memory:")) as db:
        with db:
            db.execute("CREATE TABLE dispatch (name TEXT NOT NULL)")
            db.executemany("INSERT INTO dispatch VALUES (?)", [(name,) for name in names])
        for _ in range(startups):
            with db:
                db.execute("BEGIN")
                version, = db.execute("PRAGMA user_version").fetchone()
                if version == 0:
                    db.execute("ALTER TABLE dispatch ADD COLUMN state TEXT NOT NULL DEFAULT 'queued'")
                    db.execute("PRAGMA user_version = 1")
        version, = db.execute("PRAGMA user_version").fetchone()
        rows = [list(row) for row in db.execute("SELECT name, state FROM dispatch ORDER BY rowid")]
    return {"version": version, "rows": rows}
