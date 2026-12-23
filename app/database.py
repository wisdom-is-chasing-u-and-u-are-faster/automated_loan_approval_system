"""Database connection and initialization utilities."""
import sqlite3
import json
from pathlib import Path
from contextlib import contextmanager
from typing import Generator
from app.config import DB_PATH

def get_connection(db_path: str = None) -> sqlite3.Connection:
    target_path = db_path or DB_PATH
    conn = sqlite3.connect(target_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

@contextmanager
def get_db_cursor(db_path: str = None) -> Generator[sqlite3.Cursor, None, None]:
    conn = get_connection(db_path)
    cursor = conn.cursor()
    try:
        yield cursor
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def ensure_db_initialized(db_path: str = None):
    target_path = db_path or DB_PATH
    root_dir = Path(__file__).resolve().parent.parent
    schema_file = root_dir / "db" / "schema.sql"
    seed_file = root_dir / "db" / "seed.sql"

    conn = sqlite3.connect(target_path)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='rule_versions';")
    if not cursor.fetchone():
        if schema_file.exists():
            conn.executescript(schema_file.read_text(encoding="utf-8"))
        if seed_file.exists():
            conn.executescript(seed_file.read_text(encoding="utf-8"))
        conn.commit()
    conn.close()
