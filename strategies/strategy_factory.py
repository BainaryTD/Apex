"""
strategies/strategy_factory.py
────────────────────────────────
Factory to create strategy instances by name.
Add new strategies here without touching other code.
"""

from strategies.base_strategy import BaseStrategy, StrategyConfig
from utils.logger import get_logger

logger = get_logger(__name__)

# Registry: name → class
_REGISTRY = {}


def register_strategy(name: str):
    """Decorator to register a strategy class."""
    def decorator(cls):
        _REGISTRY[name.upper()] = cls
        return cls
    return decorator


def create_strategy(name: str, config_params: dict = None, timeframe: str = "1h") -> BaseStrategy:
    """
    Factory method. Returns an instantiated strategy.
    
    Args:
        name:          Strategy name key (case-insensitive)
        config_params: Dict of strategy-specific parameters
        timeframe:     Candle timeframe
    
    Returns:
        BaseStrategy instance
    
    Raises:
        ValueError: If strategy name is not registered
    """
    cls = _REGISTRY.get(name.upper())
    if cls is None:
        available = list(_REGISTRY.keys())
        raise ValueError(
            f"Unknown strategy '{name}'. Available: {available}"
        )
    config = StrategyConfig(
        name=name.upper(),
        timeframe=timeframe,
        params=config_params or {},
    )
    logger.info(f"Creating strategy: {name} | params={config_params}")
    return cls(config)


def get_available_strategies() -> list[str]:
    """Return list of registered strategy names for UI dropdowns."""
    return list(_REGISTRY.keys())


# ── Auto-register built-in strategies ────────────────────────────────────────

from strategies.ema_rsi_strategy import EmaRsiStrategy
_REGISTRY["EMA_RSI"] = EmaRsiStrategy

# To add more strategies later:
# from strategies.macd_strategy import MacdStrategy
# _REGISTRY["MACD"] = MacdStrategy
