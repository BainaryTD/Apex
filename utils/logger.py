"""
utils/logger.py
────────────────
Centralized logging configuration for the Trading Bot.

Features:
- Colored console output (colorlog)
- File logging with rotation
- Database log handler (optional)
- get_logger() factory for consistent naming

Usage:
    from utils.logger import get_logger
    logger = get_logger(__name__)
    logger.info("Bot started")
    logger.error("Connection failed: %s", err)
"""

import logging
import logging.handlers
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional

try:
    import colorlog
    HAS_COLORLOG = True
except ImportError:
    HAS_COLORLOG = False

# ── Config ────────────────────────────────────────────────────────────────────
_LOG_DIR = Path(__file__).parent.parent / "logs"
_LOG_DIR.mkdir(exist_ok=True)


# ── Qt Signal Bridge (optional — set by UI layer) ─────────────────────────────
# The UI log viewer will install a handler here via install_qt_handler()
_qt_log_handler: Optional[logging.Handler] = None


class _QtSignalHandler(logging.Handler):
    """
    Custom log handler that emits log records to a PyQt signal.
    Installed by the UI layer — not imported by core logic.
    
    Thread safety note: PyQt signals are thread-safe for cross-thread
    emission, which is why this approach works even when loggers are
    called from background threads.
    """
    def __init__(self, signal_emitter):
        super().__init__()
        self._signal = signal_emitter  # expects callable(str)

    def emit(self, record: logging.LogRecord):
        try:
            msg = self.format(record)
            self._signal(record.levelname, msg)
        except Exception:
            self.handleError(record)


def install_qt_handler(signal_emitter) -> None:
    """
    Called by the UI's LogViewer widget to route log messages to the UI.
    
    Args:
        signal_emitter: callable(level: str, message: str)
    """
    global _qt_log_handler
    handler = _QtSignalHandler(signal_emitter)
    handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S"
    ))
    _qt_log_handler = handler
    logging.getLogger().addHandler(handler)


# ── Logger Factory ────────────────────────────────────────────────────────────

def get_logger(name: str, level: Optional[str] = None) -> logging.Logger:
    """
    Get or create a logger with the given name.
    First call configures root logger with console + file handlers.
    
    Args:
        name: Module name, e.g. __name__
        level: Override log level for this specific logger
    
    Returns:
        Configured logging.Logger instance
    """
    _ensure_root_configured()
    logger = logging.getLogger(name)
    if level:
        logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    return logger


# ── Internal Setup ────────────────────────────────────────────────────────────
_root_configured = False


def _ensure_root_configured():
    global _root_configured
    if _root_configured:
        return
    _root_configured = True

    # Import settings lazily to avoid circular imports at module load time
    try:
        from config.settings import settings
        log_level_str = settings.log_level.upper()
    except Exception:
        log_level_str = "INFO"

    log_level = getattr(logging, log_level_str, logging.INFO)
    root = logging.getLogger()
    root.setLevel(logging.DEBUG)  # Root accepts all; handlers filter

    # ── Console Handler ───────────────────────────────────────────────────
    if HAS_COLORLOG:
        fmt = colorlog.ColoredFormatter(
            "%(log_color)s%(asctime)s [%(levelname)-8s]%(reset)s "
            "%(cyan)s%(name)s%(reset)s: %(message)s",
            datefmt="%H:%M:%S",
            log_colors={
                "DEBUG":    "white",
                "INFO":     "green",
                "WARNING":  "yellow",
                "ERROR":    "red",
                "CRITICAL": "bold_red",
            }
        )
    else:
        fmt = logging.Formatter(
            "%(asctime)s [%(levelname)-8s] %(name)s: %(message)s",
            datefmt="%H:%M:%S"
        )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(fmt)
    root.addHandler(console_handler)

    # ── File Handler (rotating, max 5MB × 3 backups) ──────────────────────
    log_filename = _LOG_DIR / f"trading_bot_{datetime.now().strftime('%Y%m%d')}.log"
    file_handler = logging.handlers.RotatingFileHandler(
        log_filename,
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=3,
        encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)  # Always log everything to file
    file_handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)-8s] %(name)s (%(filename)s:%(lineno)d): %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    ))
    root.addHandler(file_handler)

    # ── Silence noisy third-party loggers ────────────────────────────────
    for noisy in ["urllib3", "requests", "yfinance", "peewee", "PIL"]:
        logging.getLogger(noisy).setLevel(logging.WARNING)

    root.info("=" * 60)
    root.info("Trading Bot Pro — Logger initialized")
    root.info(f"Log level: {log_level_str} | Log file: {log_filename}")
    root.info("=" * 60)
