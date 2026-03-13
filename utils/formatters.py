"""
utils/formatters.py
────────────────────
Utility functions for formatting numbers, prices, and dates
consistently across the UI and reports.
"""

from datetime import datetime
from typing import Optional
import pytz


def fmt_price(value: float, decimals: int = 2, symbol: str = "") -> str:
    """Format a price with commas and optional currency symbol."""
    if value is None:
        return "—"
    formatted = f"{value:,.{decimals}f}"
    return f"{symbol}{formatted}" if symbol else formatted


def fmt_pnl(value: float, decimals: int = 2) -> str:
    """Format PnL with + prefix for positive."""
    if value is None:
        return "—"
    prefix = "+" if value > 0 else ""
    return f"{prefix}{value:,.{decimals}f}"


def fmt_pct(value: float, decimals: int = 2) -> str:
    """Format percentage value."""
    if value is None:
        return "—"
    prefix = "+" if value > 0 else ""
    return f"{prefix}{value:.{decimals}f}%"


def fmt_volume(value: float) -> str:
    """Format large volume with K/M/B suffix."""
    if value is None:
        return "—"
    if value >= 1_000_000_000:
        return f"{value/1_000_000_000:.2f}B"
    if value >= 1_000_000:
        return f"{value/1_000_000:.2f}M"
    if value >= 1_000:
        return f"{value/1_000:.2f}K"
    return f"{value:.2f}"


def fmt_timestamp(ts: float, fmt: str = "%Y-%m-%d %H:%M:%S", tz: str = "Asia/Bangkok") -> str:
    """Convert Unix timestamp to human-readable string."""
    if not ts:
        return "—"
    try:
        timezone = pytz.timezone(tz)
        dt = datetime.fromtimestamp(ts, tz=pytz.utc).astimezone(timezone)
        return dt.strftime(fmt)
    except Exception:
        return str(ts)


def fmt_duration(seconds: float) -> str:
    """Format duration in seconds to human-readable h m s string."""
    if seconds < 0:
        return "—"
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    if hours > 0:
        return f"{hours}h {minutes}m"
    if minutes > 0:
        return f"{minutes}m {secs}s"
    return f"{secs}s"


def price_decimals(price: float) -> int:
    """Auto-detect appropriate decimal places based on price magnitude."""
    if price is None or price == 0:
        return 2
    if price < 0.001:
        return 8
    if price < 1:
        return 6
    if price < 100:
        return 4
    return 2


def color_for_value(value: float) -> str:
    """Return CSS/QSS color string based on positive/negative value."""
    if value > 0:
        return "#00c853"   # green
    if value < 0:
        return "#f44336"   # red
    return "#9e9e9e"        # neutral gray
