"""
core/enums.py
─────────────
All enumerations used across the trading system.

Design principle: Centralise all enums to avoid magic strings and
enable IDE autocompletion + type safety across every module.
"""

from enum import Enum, auto


# ── Bot / Application State ───────────────────────────────────────────────────

class BotMode(str, Enum):
    """Current operating mode of the trading bot."""
    IDLE = "IDLE"
    PAPER = "PAPER"
    BACKTEST = "BACKTEST"
    LIVE = "LIVE"


class BotStatus(str, Enum):
    """Runtime status within a mode."""
    STOPPED = "STOPPED"
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    STOPPING = "STOPPING"
    ERROR = "ERROR"


# ── Market Data ───────────────────────────────────────────────────────────────

class AssetType(str, Enum):
    """Asset class category."""
    CRYPTO = "CRYPTO"
    STOCK = "STOCK"
    GOLD = "GOLD"
    FOREX = "FOREX"


class Timeframe(str, Enum):
    """Supported OHLCV timeframes."""
    M1  = "1m"
    M5  = "5m"
    M15 = "15m"
    M30 = "30m"
    H1  = "1h"
    H4  = "4h"
    D1  = "1d"
    W1  = "1w"

    @classmethod
    def to_yfinance(cls, tf: "Timeframe") -> str:
        """Map our timeframe to yfinance interval string."""
        mapping = {
            cls.M1: "1m", cls.M5: "5m", cls.M15: "15m", cls.M30: "30m",
            cls.H1: "1h", cls.H4: "4h", cls.D1: "1d", cls.W1: "1wk",
        }
        return mapping.get(tf, "1h")

    @classmethod
    def to_binance(cls, tf: "Timeframe") -> str:
        """Map our timeframe to Binance kline interval string."""
        mapping = {
            cls.M1: "1m", cls.M5: "5m", cls.M15: "15m", cls.M30: "30m",
            cls.H1: "1h", cls.H4: "4h", cls.D1: "1d", cls.W1: "1w",
        }
        return mapping.get(tf, "1h")


# ── Trading ───────────────────────────────────────────────────────────────────

class Side(str, Enum):
    """Order direction."""
    BUY = "BUY"
    SELL = "SELL"


class SignalType(str, Enum):
    """Trading signal result from a strategy."""
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class OrderType(str, Enum):
    """Order execution type."""
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP_LOSS = "STOP_LOSS"
    TAKE_PROFIT = "TAKE_PROFIT"


class OrderStatus(str, Enum):
    """Lifecycle status of an order."""
    PENDING = "PENDING"
    OPEN = "OPEN"
    FILLED = "FILLED"
    PARTIAL = "PARTIAL"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class TradeStatus(str, Enum):
    """Status of a trade (position lifecycle)."""
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"


# ── Risk ──────────────────────────────────────────────────────────────────────

class RiskCheckResult(str, Enum):
    """Result of a risk manager validation."""
    ALLOWED = "ALLOWED"
    BLOCKED_MAX_POSITIONS = "BLOCKED_MAX_POSITIONS"
    BLOCKED_DAILY_LOSS = "BLOCKED_DAILY_LOSS"
    BLOCKED_MAX_DRAWDOWN = "BLOCKED_MAX_DRAWDOWN"
    BLOCKED_INVALID_SIZE = "BLOCKED_INVALID_SIZE"


# ── Log ───────────────────────────────────────────────────────────────────────

class LogLevel(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"
