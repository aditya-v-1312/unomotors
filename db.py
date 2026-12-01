#!/usr/bin/env python3
"""Unified database compatibility layer (SQLite locally, PostgreSQL / Neon via DATABASE_URL)."""

import decimal
import os
import re
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("UNO_DB_PATH") or os.path.join(BASE_DIR, "uno_motors.db")


def _load_env_files() -> None:
    """Load .env and .env.local into os.environ without overriding explicit shell env vars."""
    protected = set(os.environ.keys())
    for fname in (".env", ".env.local"):
        fpath = os.path.join(BASE_DIR, fname)
        if not os.path.exists(fpath):
            continue
        with open(fpath, "r", encoding="utf-8") as f:
            for raw_line in f:
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                if line.startswith("export "):
                    line = line[7:].strip()
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip()
                if len(val) >= 2 and ((val[0] == val[-1] == '"') or (val[0] == val[-1] == "'")):
                    val = val[1:-1]
                if key and key not in protected:
                    os.environ[key] = val


def _normalize_pg_url(raw: str) -> str:
    s = (raw or "").strip()
    if s.startswith("postgres://"):
        s = "postgresql://" + s[len("postgres://"):]
    return s


_load_env_files()

DATABASE_URL = _normalize_pg_url(os.environ.get("DATABASE_URL", ""))
DATABASE_URL_UNPOOLED = _normalize_pg_url(os.environ.get("DATABASE_URL_UNPOOLED", "")) or DATABASE_URL
IS_POSTGRES = DATABASE_URL.startswith("postgresql://")


class DualRow:
    """Row wrapper supporting both row['col'] and row[index] access like sqlite3.Row."""

    def __init__(self, columns: list[str], values: tuple):
        self._columns = columns
        self._values = values
        self._map = {col: values[idx] for idx, col in enumerate(columns)}

    def __getitem__(self, key):
        if isinstance(key, (int, slice)):
            return self._values[key]
        return self._map[key]

    def __contains__(self, key) -> bool:
        return key in self._map

    def __len__(self) -> int:
        return len(self._values)

    def __iter__(self):
        return iter(self._values)

    def keys(self) -> list[str]:
        return list(self._columns)

    def get(self, key: str, default=None):
        return self._map.get(key, default)

    def items(self):
        return [(c, self._values[i]) for i, c in enumerate(self._columns)]

    def __repr__(self) -> str:
        return f"DualRow({dict(self.items())!r})"


def _adapt_pg_sql(sql: str, has_params: bool) -> str:
    """Convert SQLite '?' placeholders outside single-quoted literals to '%s' for psycopg."""
    out: list[str] = []
    in_quote = False
    i = 0
    n = len(sql)
    while i < n:
        ch = sql[i]
        if ch == "'":
            out.append(ch)
            if in_quote and i + 1 < n and sql[i + 1] == "'":
                out.append("'")
                i += 2
                continue
            in_quote = not in_quote
        elif ch == "?" and not in_quote:
            out.append("%s")
        elif ch == "%" and has_params:
            out.append("%%")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


class _DummyCursor:
    rowcount = 0
    lastrowid = None

    def fetchone(self):
        return None

    def fetchall(self):
        return []


def _coerce_pg_val(val):
    if isinstance(val, decimal.Decimal):
        return int(val) if val == val.to_integral_value() else float(val)
    return val


class PgCursorWrapper:
    """Wraps a psycopg cursor to expose DualRow results cleanly."""

    def __init__(self, cur):
        self._cur = cur
        self._cols = [d.name for d in cur.description] if cur.description else []
        self.lastrowid = None

    @property
    def rowcount(self) -> int:
        return self._cur.rowcount

    def fetchone(self):
        row = self._cur.fetchone()
        if row is None:
            return None
        return DualRow(self._cols, tuple(_coerce_pg_val(v) for v in row))

    def fetchall(self) -> list[DualRow]:
        rows = self._cur.fetchall()
        return [DualRow(self._cols, tuple(_coerce_pg_val(v) for v in r)) for r in rows]


class PgConnWrapper:
    """Minimal sqlite3.Connection-compatible wrapper around a psycopg PostgreSQL connection."""

    is_postgres = True

    def __init__(self, raw_conn):
        self._conn = raw_conn

    def execute(self, sql: str, params=()):
        stripped = sql.strip()
        if stripped.upper().startswith("PRAGMA"):
            return _DummyCursor()
        has_params = params is not None and len(params) > 0
        adapted = _adapt_pg_sql(sql, has_params=has_params)
        cur = self._conn.cursor()
        if has_params:
            cur.execute(adapted, tuple(params))
        else:
            cur.execute(adapted)
        return PgCursorWrapper(cur)

    def executemany(self, sql: str, seq_of_params) -> int:
        params_list = [tuple(p) for p in seq_of_params]
        if not params_list:
            return 0
        adapted = _adapt_pg_sql(sql, has_params=True)
        cur = self._conn.cursor()
        cur.executemany(adapted, params_list)
        return len(params_list)

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()

    def close(self) -> None:
        self._conn.close()


def get_conn(direct: bool = False):
    """Open a database connection (pooled Neon PostgreSQL by default, unpooled when direct=True, else local SQLite)."""
    if IS_POSTGRES:
        import psycopg
        dsn = DATABASE_URL_UNPOOLED if direct else DATABASE_URL
        # Disable auto-prepared statements on pooled (-pooler / PgBouncer) connections
        prep = 5 if direct else None
        raw = psycopg.connect(dsn, connect_timeout=15, prepare_threshold=prep)
        return PgConnWrapper(raw)

    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def insert_returning_id(conn, sql: str, params=()) -> int:
    """Execute an INSERT statement and return the generated integer primary key `id`."""
    if getattr(conn, "is_postgres", False):
        cleaned = sql.strip().rstrip(";")
        if "RETURNING" not in cleaned.upper():
            cleaned = f"{cleaned} RETURNING id"
        cur = conn.execute(cleaned, params)
        row = cur.fetchone()
        return int(row[0])

    cur = conn.execute(sql, params)
    return int(cur.lastrowid)


def execute_ddl(conn, ddl_script: str) -> None:
    """Execute a multi-statement schema DDL block on either SQLite or PostgreSQL."""
    if not getattr(conn, "is_postgres", False):
        conn.executescript(ddl_script)
        return

    pg_ddl = ddl_script.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
    for col in (
        "parts_price",
        "oil_price",
        "fitting_charges",
        "total_amount",
        "total_spend",
        "last_km",
        "next_due_km",
        "kms",
        "current_km",
    ):
        pg_ddl = re.sub(rf"\b{col}\s+INTEGER\b", f"{col} BIGINT", pg_ddl)

    # Split cleanly by semicolon outside string literals
    stmts: list[str] = []
    buf: list[str] = []
    in_quote = False
    i = 0
    n = len(pg_ddl)
    while i < n:
        ch = pg_ddl[i]
        if ch == "'":
            buf.append(ch)
            if in_quote and i + 1 < n and pg_ddl[i + 1] == "'":
                buf.append("'")
                i += 2
                continue
            in_quote = not in_quote
        elif ch == ";" and not in_quote:
            stmt = "".join(buf).strip()
            if stmt and not stmt.upper().startswith("PRAGMA"):
                stmts.append(stmt)
            buf = []
        else:
            buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail and not tail.upper().startswith("PRAGMA"):
        stmts.append(tail)

    for stmt in stmts:
        conn.execute(stmt)


def get_table_columns(conn, table_name: str) -> set[str]:
    """Return existing column names for `table_name`."""
    if getattr(conn, "is_postgres", False):
        rows = conn.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_schema = 'public' AND table_name = ?",
            (table_name,),
        ).fetchall()
        return {r[0] for r in rows}
    rows = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    return {r[1] for r in rows}
