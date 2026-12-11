"""The demo's log: one row per question that reached the model, in a SQLite file (week 7).

A row keeps the numbers, never the words: no question and no answer is stored, so there is nothing personal to
leak or to delete later (week 24, deck 5: keep less). The trace id is what you search for when a visitor says
"it broke". /demo/stats and the spend cap both read these rows.
"""
import sqlite3
import threading

SCHEMA = """CREATE TABLE IF NOT EXISTS questions (
    trace_id   TEXT PRIMARY KEY,
    time       REAL NOT NULL,      -- seconds since 1970
    visitor    TEXT NOT NULL,
    ok         INTEGER NOT NULL,   -- 1 when the visitor got an answer
    cost_micro INTEGER NOT NULL,   -- millionths of a dollar
    latency_ms INTEGER NOT NULL
)"""


class Store:
    def __init__(self, path):
        self.path = path
        self.lock = threading.Lock()   # one writer at a time, however many questions arrive at once
        db = self.connect()
        with db:
            db.execute(SCHEMA)
        db.close()

    def connect(self):
        return sqlite3.connect(self.path, timeout=10)   # one connection per piece of work, closed after (week 7)

    def add(self, trace_id, time, visitor, ok, cost_micro, latency_ms):
        with self.lock:
            db = self.connect()
            with db:
                db.execute("INSERT INTO questions (trace_id, time, visitor, ok, cost_micro, latency_ms) VALUES (?, ?, ?, ?, ?, ?)",
                           (trace_id, time, visitor, 1 if ok else 0, int(cost_micro), int(latency_ms)))
            db.close()

    def since(self, start):
        """Every row from `start` (seconds since 1970) on, as dicts."""
        db = self.connect()
        rows = db.execute("SELECT visitor, ok, cost_micro, latency_ms FROM questions WHERE time >= ?", (start,)).fetchall()
        db.close()
        return [{"visitor": v, "ok": bool(ok), "cost_micro": c, "latency_ms": ms} for v, ok, c, ms in rows]

    def spent_micro(self):
        """Everything this demo has ever spent: the spend cap starts from here after a restart."""
        db = self.connect()
        total, = db.execute("SELECT COALESCE(SUM(cost_micro), 0) FROM questions").fetchone()
        db.close()
        return total
