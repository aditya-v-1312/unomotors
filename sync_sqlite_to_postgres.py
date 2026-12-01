#!/usr/bin/env python3
"""Copy all local SQLite (uno_motors.db) data into a Neon/PostgreSQL DATABASE_URL once."""

import os
import sqlite3
import sys

from db import DB_PATH, IS_POSTGRES, _adapt_pg_sql, get_conn
from seed_db import create_schema, migrate_schema

TABLES_IN_ORDER = [
    ("users", "id"),
    ("service_rules", None),
    ("app_settings", None),
    ("vehicles", "id"),
    ("vehicle_requests", "id"),
    ("visits", "id"),
    ("call_list", "id"),
    ("audit_logs", "id"),
]


def sync() -> None:
    if not IS_POSTGRES:
        print("Error: set DATABASE_URL=postgresql://... before running this script.", file=sys.stderr)
        sys.exit(1)
    if not os.path.exists(DB_PATH):
        print(f"Error: local SQLite file not found at {DB_PATH}", file=sys.stderr)
        sys.exit(1)

    src = sqlite3.connect(DB_PATH)
    src.row_factory = sqlite3.Row
    dst = get_conn(direct=True)
    try:
        create_schema(dst)
        migrate_schema(dst)

        # Clear target tables in reverse dependency order so re-running is idempotent
        for table_name, _ in reversed(TABLES_IN_ORDER):
            dst.execute(f"DELETE FROM {table_name}")
        dst.execute("DELETE FROM sessions")

        pg_cur = dst._conn.cursor()
        for table_name, pk_col in TABLES_IN_ORDER:
            rows = src.execute(f"SELECT * FROM {table_name}").fetchall()
            if not rows:
                print(f"  {table_name}: 0 rows")
                continue
            cols = rows[0].keys()
            col_list = ", ".join(cols)
            placeholders = ", ".join(["?"] * len(cols))
            pg_sql = _adapt_pg_sql(f"INSERT INTO {table_name} ({col_list}) VALUES ({placeholders})", has_params=True)
            pg_cur.executemany(pg_sql, [tuple(row[c] for c in cols) for row in rows])
            if pk_col:
                dst.execute(
                    f"SELECT setval(pg_get_serial_sequence('{table_name}', '{pk_col}'), COALESCE((SELECT MAX({pk_col}) FROM {table_name}), 1), true)"
                )
            print(f"  {table_name}: copied {len(rows)} rows")

        dst.commit()
        print("Sync to PostgreSQL completed successfully.")
    except Exception:
        dst.rollback()
        raise
    finally:
        src.close()
        dst.close()


if __name__ == "__main__":
    sync()
