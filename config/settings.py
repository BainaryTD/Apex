"""
config/settings.py
──────────────────
Central configuration loader. Reads from .env file (or environment
variables) and exposes a typed Settings object used across the entire app.

Design decision: Use a simple dataclass + dotenv instead of pydantic
for MVP to minimise dependencies. Can be migrated to pydantic-settings
for production without changing the public interface.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv

# ── Load .env from project root ───────────────────────────────────────────────
_ROOT = Path(__file__).parent.parent
_ENV_FILE = _ROOT / ".env"
if _ENV_FILE.exists():
    load_dotenv(_ENV_FILE)
else:
    # Fall back to .env.example so dev can run without real secrets
    load_dotenv(_ROOT / ".env.example")


def _get(key: str, default: str = "") -> str:
    return os.environ.get(key, default)


def _get_float(key: str, default: float) -> float:
    try:
        return float(os.environ.get(key, default))
    except (ValueError, TypeError):
        return default


def _get_int(key: str, default: int) -> int:
    try:
        return int(os.environ.get(key, default))
    except (ValueError, TypeError):
        return default


def _get_bool(key: str, default: bool) -> bool:
    val = os.environ.get(key, str(default)).lower()
    return val in ("true", "1", "yes")


# ── Settings Dataclass ────────────────────────────────────────────────────────

@dataclass
class AppSettings:
    # Application
    app_mode: str = "paper"          # 'paper' | 'live'
    log_level: str = "INFO"
    app_name: str = "Trading Bot Pro"
    version: str = "1.0.0-MVP"

    # Database
    db_path: str = "./data/trading_bot.db"

    # Binance
    binance_api_key: str = ""
    binance_api_secret: str = ""
    binance_testnet: bool = True

    # Alpaca
    alpaca_api_key: str = ""
    alpaca_api_secret: str = ""
    alpaca_base_url: str = "https://paper-api.alpaca.markets"

    # Polling
    polling_interval_seconds: int = 60

    # Default Trading
    default_symbol: str = "BTCUSDT"
    default_timeframe: str = "1h"
    default_initial_capital: float = 10_000.0

    # Risk Defaults
    risk_per_trade: float = 1.0
    stop_loss_pct: float = 2.0
    take_profit_pct: float = 4.0
    max_open_positions: int = 5
    max_daily_loss_pct: float = 5.0
    max_drawdown_pct: float = 15.0

    # Strategy Defaults
    ema_fast: int = 9
    ema_slow: int = 21
    rsi_period: int = 14
    rsi_oversold: float = 30.0
    rsi_overbought: float = 70.0

    # Notification
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""

    @property
    def is_live(self) -> bool:
        return self.app_mode.lower() == "live"

    @property
    def is_paper(self) -> bool:
        return self.app_mode.lower() == "paper"

    @property
    def db_abs_path(self) -> Path:
        """Always return absolute path to DB, relative to project root."""
        p = Path(self.db_path)
        if not p.is_absolute():
            p = _ROOT / p
        p.parent.mkdir(parents=True, exist_ok=True)
        return p


def load_settings() -> AppSettings:
    """Factory: build AppSettings from environment variables."""
    return AppSettings(
        app_mode=_get("APP_MODE", "paper"),
        log_level=_get("LOG_LEVEL", "INFO"),

        db_path=_get("DB_PATH", "./data/trading_bot.db"),

        binance_api_key=_get("BINANCE_API_KEY"),
        binance_api_secret=_get("BINANCE_API_SECRET"),
        binance_testnet=_get_bool("BINANCE_TESTNET", True),

        alpaca_api_key=_get("ALPACA_API_KEY"),
        alpaca_api_secret=_get("ALPACA_API_SECRET"),
        alpaca_base_url=_get("ALPACA_BASE_URL", "https://paper-api.alpaca.markets"),

        polling_interval_seconds=_get_int("POLLING_INTERVAL_SECONDS", 60),
        default_symbol=_get("DEFAULT_SYMBOL", "BTCUSDT"),
        default_timeframe=_get("DEFAULT_TIMEFRAME", "1h"),
        default_initial_capital=_get_float("DEFAULT_INITIAL_CAPITAL", 10_000.0),

        risk_per_trade=_get_float("DEFAULT_RISK_PER_TRADE", 1.0),
        stop_loss_pct=_get_float("DEFAULT_STOP_LOSS_PCT", 2.0),
        take_profit_pct=_get_float("DEFAULT_TAKE_PROFIT_PCT", 4.0),
        max_open_positions=_get_int("DEFAULT_MAX_OPEN_POSITIONS", 5),
        max_daily_loss_pct=_get_float("DEFAULT_MAX_DAILY_LOSS_PCT", 5.0),
        max_drawdown_pct=_get_float("DEFAULT_MAX_DRAWDOWN_PCT", 15.0),

        ema_fast=_get_int("DEFAULT_EMA_FAST", 9),
        ema_slow=_get_int("DEFAULT_EMA_SLOW", 21),
        rsi_period=_get_int("DEFAULT_RSI_PERIOD", 14),
        rsi_oversold=_get_float("DEFAULT_RSI_OVERSOLD", 30.0),
        rsi_overbought=_get_float("DEFAULT_RSI_OVERBOUGHT", 70.0),

        telegram_bot_token=_get("TELEGRAM_BOT_TOKEN"),
        telegram_chat_id=_get("TELEGRAM_CHAT_ID"),
    )


# ── Singleton ─────────────────────────────────────────────────────────────────
# Import this object throughout the app: `from config.settings import settings`
settings: AppSettings = load_settings()
