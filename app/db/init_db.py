#!/usr/bin/env python3
"""Database initialization script for Automatic Loan Approval System."""
import os
import sys
import sqlite3
from pathlib import Path

def init_database(db_path: str = None) -> None:
    if not db_path:
        db_path = os.environ.get("SQLITE_DB_PATH") or os.environ.get("DATABASE_PATH") or "app.db"
    
    # Locate schema and seed files relative to repo root
    current_file = Path(__file__).resolve()
    repo_root = current_file.parent.parent.parent
    
    schema_path = repo_root / "db" / "schema.sql"
    seed_path = repo_root / "db" / "seed.sql"
    
    if not schema_path.exists():
        # Fallback to local cwd
        schema_path = Path("db/schema.sql")
        seed_path = Path("db/seed.sql")
        
    db_file = Path(db_path)
    if str(db_file.parent) not in ("", "."):
        db_file.parent.mkdir(parents=True, exist_ok=True)
        
    conn = sqlite3.connect(str(db_file))
    cursor = conn.cursor()
    
    if schema_path.exists():
        schema_sql = schema_path.read_text(encoding="utf-8")
        conn.executescript(schema_sql)
        print(f"Executed schema from {schema_path}")
        
    if seed_path.exists():
        seed_sql = seed_path.read_text(encoding="utf-8")
        conn.executescript(seed_sql)
        print(f"Executed seed from {seed_path}")
        
    conn.commit()
    conn.close()
    print(f"Database initialized successfully at {db_path}")

if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else None
    init_database(target)
