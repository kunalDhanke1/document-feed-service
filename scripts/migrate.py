import os
from pathlib import Path
import psycopg

with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())")
    for path in sorted(Path("migrations").glob("*.sql")):
        version = path.name
        if conn.execute("SELECT 1 FROM schema_migrations WHERE version=%s", (version,)).fetchone():
            continue
        conn.execute(path.read_text())
        conn.execute("INSERT INTO schema_migrations(version) VALUES (%s)", (version,))
        print(f"Applied {version}")
