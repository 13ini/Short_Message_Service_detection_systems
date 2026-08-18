"""
ui/database.py
================
Phase 2 — single source of truth for the local SQLite schema and
connection handling. Every other Phase 2 module (auth.py, history.py,
dashboard.py, admin.py, profile.py) imports `get_connection()` /
`init_db()` from here rather than opening its own connection or defining
its own `CREATE TABLE`, so the schema only exists in one place.

Design notes:
    - SQLite only, one file (`data/app.db`), created automatically on
      first run — no cloud database, nothing to configure, works fully
      offline, per the brief's explicit requirement.
    - Four tables, matching the brief exactly:
        users            — accounts (Premium + Admin; Guest = no account)
        analysis_history — analyses a Premium/Admin user explicitly saved
        feedback         — every 👍/👎 submitted, by anyone (user_id is
                             NULL for Guest submissions — feedback is not
                             restricted to logged-in users)
        saved_reports    — an audit trail of every PDF/CSV/TXT export a
                             Premium/Admin user generates from the Export
                             page (what was exported, in what format, when)
    - This replaces Phase 1's `ui/auth.py`-only schema (which had a
      simpler `users` table with no email/role, and a `saved_analyses`
      table). Phase 1 shipped `data/app.db` was never included in the
      delivered zip (regenerated fresh on first run), so there is no
      real migration concern for existing installs — a fresh run just
      creates the new schema.
"""

import os
import sqlite3
from contextlib import contextmanager


def get_db_path(root: str) -> str:
    data_dir = os.path.join(root, "data")
    os.makedirs(data_dir, exist_ok=True)
    return os.path.join(data_dir, "app.db")


@contextmanager
def get_connection(root: str):
    conn = sqlite3.connect(get_db_path(root))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(root: str):
    """Idempotent — safe to call on every app start (app.py does)."""
    with get_connection(root) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'premium'
                    CHECK (role IN ('premium', 'admin')),
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS analysis_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                message TEXT NOT NULL,
                prediction TEXT NOT NULL,
                confidence REAL,
                threat_score INTEGER,
                risk TEXT,
                scam_type TEXT,
                language TEXT,
                is_favourite INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                message TEXT NOT NULL,
                prediction TEXT,
                scam_type TEXT,
                confidence REAL,
                feedback TEXT NOT NULL CHECK (feedback IN ('correct', 'incorrect')),
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS saved_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                analysis_id INTEGER,
                format TEXT NOT NULL CHECK (format IN ('pdf', 'csv', 'txt')),
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (analysis_id) REFERENCES analysis_history(id) ON DELETE SET NULL
            )
        """)
