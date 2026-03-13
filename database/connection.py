"""
database/connection.py
───────────────────────
SQLite connection manager with thread-safe connection-per-thread pattern.

Design decisions:
- Each thread gets its own SQLite connection (thread_local storage)
  because SQLite connections are NOT thread-safe when shared.
- WAL mode enabled for better concurrent read performance.
- Row factory set to sqlite3.Row for dict-like row access.

Migration path to PostgreSQL:
  Replace get_connection() to return a psycopg2 connection,
  and update SQL syntax (INTEGER AUTOINCREMENT → SERIAL, etc.)
  All repositories only call get_connection() so migration is isolated here.
"""

import sqlite3
import threading
from pathlib import Path
from utils.logger import get_logger

logger = get_logger(__name__)

# Thread-local storage: each thread holds its own connection
_thread_local = threading.local()

# Will be set by initialize_database()
_db_path: Path = None


def initialize_database(db_path: str | Path) -> None:
    """
    Must be called once at application startup (from main thread).
    Creates the DB file/directory if they don't exist.
    """
    global _db_path
    _db_path = Path(db_path)
    _db_path.parent.mkdir(parents=True, exist_ok=True)
    logger.info(f"Database path: {_db_path}")

    # Create all tables using the schema module
    from database.schema import create_all_tables
    with get_connection() as conn:
        create_all_tables(conn)
    logger.info("Database initialized ✓")


def get_connection() -> sqlite3.Connection:
    """
    Return the SQLite connection for the current thread.
    Creates a new connection if this thread doesn't have one yet.
    
    Thread safety: safe — each thread has an independent connection.
    """
    if _db_path is None:
        raise RuntimeError(
            "Database not initialized. Call initialize_database() first."
        )

    conn = getattr(_thread_local, "connection", None)
    if conn is None:
        conn = sqlite3.connect(
            str(_db_path),
            check_same_thread=False,   # We manage thread safety ourselves
            timeout=10.0,              # Wait up to 10s for locks
        )
        conn.row_factory = sqlite3.Row  # Row access by column name
        conn.execute("PRAGMA journal_mode=WAL")   # Write-Ahead Logging
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA synchronous=NORMAL")  # Balance speed + safety
        _thread_local.connection = conn
        logger.debug(f"New DB connection created for thread {threading.current_thread().name}")

    return conn


def close_connection() -> None:
    """Close the current thread's connection. Call on thread exit."""
    conn = getattr(_thread_local, "connection", None)
    if conn:
        conn.close()
        _thread_local.connection = None
        logger.debug("DB connection closed")
