"""
strategies/base_strategy.py
────────────────────────────
Abstract base class for all trading strategies.

To add a new strategy:
1. Create strategies/my_strategy.py
2. Subclass BaseStrategy
3. Implement generate_signal()
4. Register in strategy_factory.py

Strategies receive a OHLCV DataFrame and return a TradeSignal.
They must NOT access the database or UI directly.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
import pandas as pd

from core.signal_model import TradeSignal
from core.enums import SignalType
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class StrategyConfig:
    """
    Generic configuration holder for any strategy.
    Strategy-specific params live in the 'params' dict.
    """
    name: str
    timeframe: str = "1h"
    params: dict = None          # Strategy-specific params

    def __post_init__(self):
        if self.params is None:
            self.params = {}

    def get(self, key: str, default=None):
        return self.params.get(key, default)


class BaseStrategy(ABC):
    """
    Contract that all strategies must follow.
    
    Important: Strategies are stateless — they compute signals
    purely from the input DataFrame. State (position tracking)
    is managed by the Execution layer, not here.
    """

    def __init__(self, config: StrategyConfig):
        self.config = config
        self.name = config.name
        self._logger = get_logger(f"strategy.{self.name}")

    @abstractmethod
    def generate_signal(self, df: pd.DataFrame, symbol: str) -> TradeSignal:
        """
        Analyse the OHLCV DataFrame and return a trading signal.
        
        Args:
            df:     OHLCV DataFrame (columns: timestamp, open, high, low, close, volume)
                    Must have at least enough rows to compute indicators.
                    Sorted ascending by timestamp.
            symbol: The symbol being analysed
        
        Returns:
            TradeSignal — always returns something (HOLD if no signal)
        """
        ...

    @abstractmethod
    def get_min_required_bars(self) -> int:
        """
        Minimum number of candles required to compute all indicators.
        DataManager will warn if fewer candles are available.
        """
        ...

    def _make_hold_signal(self, symbol: str, price: float = 0.0, reason: str = "") -> TradeSignal:
        """Helper to create a HOLD signal."""
        return TradeSignal(
            symbol=symbol,
            signal=SignalType.HOLD,
            strategy_name=self.name,
            timeframe=self.config.timeframe,
            price=price,
            reason=reason or "No signal condition met",
        )

    def _validate_df(self, df: pd.DataFrame, symbol: str) -> bool:
        """Return True if DataFrame has enough bars for indicator computation."""
        min_bars = self.get_min_required_bars()
        if df is None or df.empty:
            self._logger.warning(f"[{symbol}] Empty DataFrame — cannot generate signal")
            return False
        if len(df) < min_bars:
            self._logger.warning(
                f"[{symbol}] Only {len(df)} bars, need {min_bars} — holding"
            )
            return False
        return True
