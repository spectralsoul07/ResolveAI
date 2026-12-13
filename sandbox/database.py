"""Deterministic, synthetic business data. API queries use read-only connections."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "runtime" / "collections.sqlite3"


def db_path():
    return Path(os.environ.get("RESOLVEAI_DB", str(DEFAULT_DB))).resolve()


def seed_database(path=None):
    path = Path(path or db_path()).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS payments (
            payment_id TEXT PRIMARY KEY,
            business_date TEXT NOT NULL,
            team TEXT NOT NULL,
            amount_paise INTEGER NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('settled','pending','failed'))
        )""")
        con.executemany("INSERT OR IGNORE INTO payments VALUES (?, ?, ?, ?, ?)", [
            ("P001", "2026-12-12", "north", 100000, "settled"),
            ("P002", "2026-12-12", "north", 50000, "settled"),
            ("P003", "2026-12-12", "north", -20000, "settled"),
            ("P004", "2026-12-12", "north", 30000, "pending"),
            ("P005", "2026-12-12", "north", 10000, "failed"),
            ("P006", "2026-12-12", "south", 80000, "settled"),
            ("P007", "2026-12-12", "south", 25000, "pending"),
            ("P008", "2026-12-11", "north", 20000, "settled"),
        ])
    return path


@contextmanager
def read_connection():
    uri = db_path().as_uri() + "?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    con.row_factory = sqlite3.Row
    try:
        yield con
    finally:
        con.close()


def get_payment_rows(day, team):
    with read_connection() as con:
        rows = con.execute(
            "SELECT * FROM payments WHERE business_date = ? AND team = ? ORDER BY payment_id",
            (day, team),
        ).fetchall()
    return [dict(row) for row in rows]
