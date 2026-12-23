"""Database initialization script for ALAS platform."""
import os
import sqlite3
from pathlib import Path

def init_db(db_path: str = None):
    if not db_path:
        db_path = os.getenv("SQLITE_DB_PATH", "alas.db")
    
    root_dir = Path(__file__).resolve().parent.parent.parent
    schema_file = root_dir / "db" / "schema.sql"
    seed_file = root_dir / "db" / "seed.sql"

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    if schema_file.exists():
        schema_sql = schema_file.read_text(encoding="utf-8")
        conn.executescript(schema_sql)
        
    if seed_file.exists():
        seed_sql = seed_file.read_text(encoding="utf-8")
        conn.executescript(seed_sql)
        
    conn.commit()
    conn.close()
    print(f"Database initialized at {db_path}")

if __name__ == "__main__":
    init_db()
