"""Database connection, table definitions and upgrades for older databases."""
import sqlite3
from contextlib import contextmanager
from config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS complaints(
    id INTEGER PRIMARY KEY AUTOINCREMENT, ref TEXT, created TEXT, created_by TEXT,
    client TEXT, phone TEXT, location TEXT, category TEXT, priority TEXT,
    description TEXT, status TEXT);
CREATE TABLE IF NOT EXISTS workorders(
    id INTEGER PRIMARY KEY AUTOINCREMENT, ref TEXT, complaint_id INTEGER, type TEXT, created TEXT, created_by TEXT,
    client TEXT, phone TEXT, location TEXT, technician TEXT, technician_id INTEGER, freelancer INTEGER, scheduled TEXT,
    instructions TEXT, materials TEXT, status TEXT, notes TEXT, completed TEXT);
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE COLLATE NOCASE, full_name TEXT, role TEXT,
    salt TEXT, password_hash TEXT, active INTEGER DEFAULT 1, created TEXT);
"""

@contextmanager
def db():
    """Open a connection, commit on success, always close."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def init_db():
    with db() as conn:
        conn.executescript(SCHEMA)
        _add_columns(conn, "complaints", {"created_by": "TEXT"})
        _add_columns(conn, "workorders", {"type": "TEXT", "client": "TEXT", "phone": "TEXT", "location": "TEXT",
                                          "created_by": "TEXT", "technician_id": "INTEGER", "freelancer": "INTEGER"})
        _backfill_old_workorders(conn)

def _add_columns(conn, table, columns):
    """Databases from earlier versions lack newer columns; add them."""
    existing = [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]
    for col, col_type in columns.items():
        if col not in existing:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_type}")

def _backfill_old_workorders(conn):
    conn.execute("UPDATE workorders SET type='Complaint repair' WHERE type IS NULL")
    for col in ("client", "phone", "location"):
        conn.execute(f"""UPDATE workorders SET {col}=(SELECT {col} FROM complaints WHERE id=complaint_id)
                         WHERE {col} IS NULL AND complaint_id IS NOT NULL""")
