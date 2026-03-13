"""
database/schema.py
───────────────────
DDL statements to create all database tables.
Called once at startup by connection.initialize_database().

Schema versioning:
  For MVP: all tables created on first run if they don't exist.
  For production: replace with Alembic migration system.
"""

import sqlite3
from utils.logger import get_logger

logger = get_logger(__name__)


# ── DDL Statements ────────────────────────────────────────────────────────────

_CREATE_MARKET_DATA = """
CREATE TABLE IF NOT EXISTS market_data (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol      TEXT    NOT NULL,
    timeframe   TEXT    NOT NULL,
    timestamp   INTEGER NOT NULL,
    open        REAL    NOT NULL,
    high        REAL    NOT NULL,
    low         REAL    NOT NULL,
    close       REAL    NOT NULL,
    volume      REAL    NOT NULL,
    source      TEXT,
    created_at  INTEGER DEFAULT (strftime('%s', 'now')),
    UNIQUE(symbol, timeframe, timestamp)
);
CREATE INDEX IF NOT EXISTS idx_market_data ON market_data(symbol, timeframe, timestamp);
"""

_CREATE_TRADES = """
CREATE TABLE IF NOT EXISTS trades (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol          TEXT    NOT NULL,
    strategy_name   TEXT    NOT NULL,
    side            TEXT    NOT NULL,
    qty             REAL    NOT NULL,
    entry_price     REAL    NOT NULL,
    exit_price      REAL,
    entry_time      INTEGER NOT NULL,
    exit_time       INTEGER,
    stop_loss       REAL,
    take_profit     REAL,
    fee             REAL    DEFAULT 0.0,
    pnl             REAL,
    status          TEXT    DEFAULT 'OPEN',
    mode            TEXT    DEFAULT 'PAPER',
    notes           TEXT,
    created_at      INTEGER DEFAULT (strftime('%s', 'now'))
);
CREATE INDEX IF NOT EXISTS idx_trades_symbol ON trades(symbol, status);
CREATE INDEX IF NOT EXISTS idx_trades_time   ON trades(entry_time);
"""

_CREATE_POSITIONS = """
CREATE TABLE IF NOT EXISTS positions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol          TEXT    NOT NULL UNIQUE,
    side            TEXT    NOT NULL,
    qty             REAL    NOT NULL,
    avg_entry       REAL    NOT NULL,
    current_price   REAL,
    stop_loss       REAL,
    take_profit     REAL,
    unrealized_pnl  REAL    DEFAULT 0.0,
    strategy_name   TEXT,
    opened_at       INTEGER,
    updated_at      INTEGER
);
"""

_CREATE_SETTINGS = """
CREATE TABLE IF NOT EXISTS settings (
    key         TEXT    PRIMARY KEY,
    value       TEXT    NOT NULL,
    updated_at  INTEGER DEFAULT (strftime('%s', 'now'))
);
"""

_CREATE_APP_LOGS = """
CREATE TABLE IF NOT EXISTS app_logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    level       TEXT    NOT NULL,
    module      TEXT,
    message     TEXT    NOT NULL,
    timestamp   INTEGER DEFAULT (strftime('%s', 'now'))
);
CREATE INDEX IF NOT EXISTS idx_logs_level     ON app_logs(level);
CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON app_logs(timestamp);
"""

_CREATE_BACKTEST_RESULTS = """
CREATE TABLE IF NOT EXISTS backtest_results (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol          TEXT    NOT NULL,
    strategy_name   TEXT    NOT NULL,
    timeframe       TEXT    NOT NULL,
    start_date      TEXT,
    end_date        TEXT,
    initial_capital REAL,
    final_capital   REAL,
    total_trades    INTEGER,
    win_trades      INTEGER,
    loss_trades     INTEGER,
    win_rate        REAL,
    max_drawdown    REAL,
    sharpe_ratio    REAL,
    total_pnl       REAL,
    result_json     TEXT,
    created_at      INTEGER DEFAULT (strftime('%s', 'now'))
);
"""

# Default settings rows inserted on first run
_DEFAULT_SETTINGS = [
    ("app_mode",               "paper"),
    ("default_symbol",         "BTCUSDT"),
    ("default_timeframe",      "1h"),
    ("initial_capital",        "10000.0"),
    ("risk_per_trade",         "1.0"),
    ("stop_loss_pct",          "2.0"),
    ("take_profit_pct",        "4.0"),
    ("max_open_positions",     "5"),
    ("max_daily_loss_pct",     "5.0"),
    ("max_drawdown_pct",       "15.0"),
    ("ema_fast",               "9"),
    ("ema_slow",               "21"),
    ("rsi_period",             "14"),
    ("rsi_oversold",           "30.0"),
    ("rsi_overbought",         "70.0"),
    ("polling_interval",       "60"),
    ("fee_rate",               "0.001"),   # 0.1% per trade
    ("slippage_pct",           "0.05"),    # 0.05% slippage for backtest
]


# ── Public API ────────────────────────────────────────────────────────────────

def create_all_tables(conn: sqlite3.Connection) -> None:
    """Execute all CREATE TABLE statements."""
    tables = [
        ("market_data",       _CREATE_MARKET_DATA),
        ("trades",            _CREATE_TRADES),
        ("positions",         _CREATE_POSITIONS),
        ("settings",          _CREATE_SETTINGS),
        ("app_logs",          _CREATE_APP_LOGS),
        ("backtest_results",  _CREATE_BACKTEST_RESULTS),
    ]
    cursor = conn.cursor()
    for name, ddl in tables:
        try:
            cursor.executescript(ddl)
            logger.debug(f"Table '{name}' ready")
        except Exception as e:
            logger.error(f"Error creating table '{name}': {e}")
            raise

    # Insert default settings (ignore duplicates)
    for key, value in _DEFAULT_SETTINGS:
        cursor.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
            (key, value)
        )

    conn.commit()
    logger.info(f"Schema created/verified — {len(tables)} tables ✓")
