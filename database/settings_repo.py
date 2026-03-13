"""
database/settings_repo.py
──────────────────────────
Key-value settings store backed by SQLite.
The UI Settings screen reads/writes using this repo.
"""

import time
from typing import Optional
from database.connection import get_connection
from utils.logger import get_logger

logger = get_logger(__name__)


def get_setting(key: str, default: Optional[str] = None) -> Optional[str]:
    """Retrieve a single setting value by key."""
    conn = get_connection()
    row = conn.execute(
        "SELECT value FROM settings WHERE key = ?", (key,)
    ).fetchone()
    return row["value"] if row else default


def set_setting(key: str, value: str) -> None:
    """Insert or update a setting."""
    conn = get_connection()
    conn.execute("""
        INSERT INTO settings (key, value, updated_at)
        VALUES (?, ?, ?)
        ON CONFLICT(key) DO UPDATE SET
            value      = excluded.value,
            updated_at = excluded.updated_at
    """, (key, value, int(time.time())))
    conn.commit()


def get_all_settings() -> dict[str, str]:
    """Return all settings as a dictionary."""
    conn = get_connection()
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    return {row["key"]: row["value"] for row in rows}


def bulk_set(settings_dict: dict[str, str]) -> None:
    """Update multiple settings at once."""
    now = int(time.time())
    conn = get_connection()
    for key, value in settings_dict.items():
        conn.execute("""
            INSERT INTO settings (key, value, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET
                value      = excluded.value,
                updated_at = excluded.updated_at
        """, (key, str(value), now))
    conn.commit()
    logger.debug(f"Bulk settings updated: {list(settings_dict.keys())}")


def get_float(key: str, default: float = 0.0) -> float:
    val = get_setting(key)
    try:
        return float(val) if val is not None else default
    except (ValueError, TypeError):
        return default


def get_int(key: str, default: int = 0) -> int:
    val = get_setting(key)
    try:
        return int(val) if val is not None else default
    except (ValueError, TypeError):
        return default


def get_bool(key: str, default: bool = False) -> bool:
    val = get_setting(key)
    if val is None:
        return default
    return val.lower() in ("true", "1", "yes")
