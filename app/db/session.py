import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager

DEFAULT_DB_PATH = os.environ.get("SQLITE_DB_PATH") or os.environ.get("DATABASE_PATH") or "app.db"

def get_db_path() -> str:
    return os.environ.get("SQLITE_DB_PATH") or os.environ.get("DATABASE_PATH") or DEFAULT_DB_PATH

def get_db_connection() -> sqlite3.Connection:
    db_path = get_db_path()
    parent = Path(db_path).parent
    if str(parent) not in ("", "."):
        parent.mkdir(parents=True, exist_ok=True)
        
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    
    # Auto-initialize if tables missing
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='applications';")
    if not cursor.fetchone():
        from app.db.init_db import init_database
        conn.close()
        init_database(db_path)
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")

    return conn

@contextmanager
def get_db():
    conn = get_db_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
