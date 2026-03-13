"""
database/trade_repo.py
───────────────────────
Repository pattern for trade operations.
All SQL for trade history is here — no SQL in business logic layer.

Thread safety: Uses get_connection() which returns a per-thread connection.
"""

import json
import time
from typing import Optional
from database.connection import get_connection
from core.signal_model import TradeRecord
from core.enums import Side, TradeStatus
from utils.logger import get_logger

logger = get_logger(__name__)


def insert_trade(trade: TradeRecord) -> int:
    """Insert a new trade and return the auto-assigned DB id."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO trades
            (symbol, strategy_name, side, qty, entry_price, exit_price,
             entry_time, exit_time, stop_loss, take_profit, fee, pnl,
             status, mode, notes)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        trade.symbol,
        trade.strategy_name,
        trade.side.value,
        trade.qty,
        trade.entry_price,
        trade.exit_price if trade.exit_price else None,
        int(trade.entry_time * 1000),
        int(trade.exit_time * 1000) if trade.exit_time else None,
        trade.stop_loss,
        trade.take_profit,
        trade.fee,
        trade.pnl if hasattr(trade, '_pnl_cache') else None,
        TradeStatus.OPEN.value if not trade.exit_price else TradeStatus.CLOSED.value,
        trade.mode,
        "",
    ))
    conn.commit()
    row_id = cur.lastrowid
    logger.debug(f"Inserted trade #{row_id}: {trade.symbol} {trade.side.value}")
    return row_id


def close_trade(trade_id: int, exit_price: float, exit_time: float, pnl: float, fee: float = 0.0) -> None:
    """Update an open trade as closed."""
    conn = get_connection()
    conn.execute("""
        UPDATE trades SET
            exit_price = ?,
            exit_time  = ?,
            pnl        = ?,
            fee        = ?,
            status     = ?
        WHERE id = ?
    """, (exit_price, int(exit_time * 1000), pnl, fee, TradeStatus.CLOSED.value, trade_id))
    conn.commit()
    logger.debug(f"Closed trade #{trade_id}, PnL={pnl:.2f}")


def get_recent_trades(limit: int = 100, symbol: Optional[str] = None) -> list[dict]:
    """Fetch recent closed trades as list of dicts."""
    conn = get_connection()
    if symbol:
        rows = conn.execute("""
            SELECT * FROM trades WHERE symbol = ?
            ORDER BY entry_time DESC LIMIT ?
        """, (symbol, limit)).fetchall()
    else:
        rows = conn.execute("""
            SELECT * FROM trades ORDER BY entry_time DESC LIMIT ?
        """, (limit,)).fetchall()
    return [dict(r) for r in rows]


def get_open_trades(symbol: Optional[str] = None) -> list[dict]:
    """Fetch all open trades."""
    conn = get_connection()
    if symbol:
        rows = conn.execute(
            "SELECT * FROM trades WHERE status=? AND symbol=?",
            (TradeStatus.OPEN.value, symbol)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM trades WHERE status=?",
            (TradeStatus.OPEN.value,)
        ).fetchall()
    return [dict(r) for r in rows]


def get_daily_pnl(date_str: str) -> float:
    """
    Get total realized PnL for a specific date (YYYY-MM-DD).
    Trades are stored as epoch ms so we convert date to epoch range.
    """
    import datetime
    try:
        dt = datetime.datetime.strptime(date_str, "%Y-%m-%d")
        start_ms = int(dt.timestamp() * 1000)
        end_ms = start_ms + 86_400_000  # +24 hours
    except ValueError:
        return 0.0

    conn = get_connection()
    row = conn.execute("""
        SELECT COALESCE(SUM(pnl), 0.0) as total
        FROM trades
        WHERE status = ? AND exit_time BETWEEN ? AND ?
    """, (TradeStatus.CLOSED.value, start_ms, end_ms)).fetchone()
    return float(row["total"]) if row else 0.0


def get_trade_stats() -> dict:
    """Aggregate statistics for portfolio summary."""
    conn = get_connection()
    row = conn.execute("""
        SELECT
            COUNT(*) as total,
            SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as winners,
            SUM(CASE WHEN pnl <= 0 THEN 1 ELSE 0 END) as losers,
            COALESCE(SUM(pnl), 0.0) as total_pnl,
            COALESCE(AVG(pnl), 0.0) as avg_pnl,
            COALESCE(MAX(pnl), 0.0) as best_trade,
            COALESCE(MIN(pnl), 0.0) as worst_trade
        FROM trades WHERE status = ?
    """, (TradeStatus.CLOSED.value,)).fetchone()
    if not row:
        return {}
    d = dict(row)
    d["win_rate"] = (d["winners"] / d["total"] * 100) if d["total"] > 0 else 0.0
    return d


def get_today_trade_count() -> int:
    """Count trades opened today."""
    import datetime
    today_start_ms = int(datetime.datetime.now().replace(
        hour=0, minute=0, second=0, microsecond=0).timestamp() * 1000)
    conn = get_connection()
    row = conn.execute(
        "SELECT COUNT(*) as cnt FROM trades WHERE entry_time >= ?",
        (today_start_ms,)
    ).fetchone()
    return int(row["cnt"]) if row else 0
