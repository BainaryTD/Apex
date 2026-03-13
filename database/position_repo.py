"""
database/position_repo.py
──────────────────────────
Repository for open positions management.
"""

import time
from typing import Optional
from database.connection import get_connection
from core.enums import Side
from utils.logger import get_logger

logger = get_logger(__name__)


def upsert_position(symbol: str, side: str, qty: float, avg_entry: float,
                    stop_loss: float = 0.0, take_profit: float = 0.0,
                    strategy_name: str = "", current_price: float = 0.0) -> None:
    """Insert or update position (one position per symbol)."""
    now_ms = int(time.time() * 1000)
    conn = get_connection()
    conn.execute("""
        INSERT INTO positions
            (symbol, side, qty, avg_entry, current_price, stop_loss,
             take_profit, strategy_name, opened_at, updated_at)
        VALUES (?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(symbol) DO UPDATE SET
            side          = excluded.side,
            qty           = excluded.qty,
            avg_entry     = excluded.avg_entry,
            current_price = excluded.current_price,
            stop_loss     = excluded.stop_loss,
            take_profit   = excluded.take_profit,
            strategy_name = excluded.strategy_name,
            updated_at    = excluded.updated_at
    """, (symbol, side, qty, avg_entry, current_price, stop_loss,
          take_profit, strategy_name, now_ms, now_ms))
    conn.commit()


def update_position_price(symbol: str, current_price: float, unrealized_pnl: float) -> None:
    """Update current price and PnL for a position (called each polling cycle)."""
    conn = get_connection()
    conn.execute("""
        UPDATE positions SET
            current_price  = ?,
            unrealized_pnl = ?,
            updated_at     = ?
        WHERE symbol = ?
    """, (current_price, unrealized_pnl, int(time.time() * 1000), symbol))
    conn.commit()


def delete_position(symbol: str) -> None:
    """Remove position (called when trade is closed)."""
    conn = get_connection()
    conn.execute("DELETE FROM positions WHERE symbol = ?", (symbol,))
    conn.commit()
    logger.debug(f"Position removed: {symbol}")


def get_all_positions() -> list[dict]:
    """Fetch all open positions."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM positions ORDER BY opened_at DESC"
    ).fetchall()
    return [dict(r) for r in rows]


def get_position(symbol: str) -> Optional[dict]:
    """Fetch position for a specific symbol."""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM positions WHERE symbol = ?", (symbol,)
    ).fetchone()
    return dict(row) if row else None


def get_position_count() -> int:
    conn = get_connection()
    row = conn.execute("SELECT COUNT(*) as cnt FROM positions").fetchone()
    return int(row["cnt"]) if row else 0


def get_total_unrealized_pnl() -> float:
    conn = get_connection()
    row = conn.execute(
        "SELECT COALESCE(SUM(unrealized_pnl), 0.0) as total FROM positions"
    ).fetchone()
    return float(row["total"]) if row else 0.0
