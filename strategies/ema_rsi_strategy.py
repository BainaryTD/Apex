"""
strategies/ema_rsi_strategy.py
───────────────────────────────
EMA Crossover + RSI Filter Strategy

Signal Logic:
  BUY  when: EMA_fast crosses ABOVE EMA_slow AND RSI < overbought threshold
  SELL when: EMA_fast crosses BELOW EMA_slow AND RSI > oversold threshold
  HOLD otherwise

Parameters (from StrategyConfig.params):
  ema_fast:       Fast EMA period (default 9)
  ema_slow:       Slow EMA period (default 21)
  rsi_period:     RSI period (default 14)
  rsi_overbought: RSI threshold to block buy signal (default 70)
  rsi_oversold:   RSI threshold to block sell signal (default 30)

Uses the 'ta' library for indicator calculation.
"""

import pandas as pd
import numpy as np
import time

from strategies.base_strategy import BaseStrategy, StrategyConfig
from core.signal_model import TradeSignal
from core.enums import SignalType
from utils.logger import get_logger

logger = get_logger(__name__)


class EmaRsiStrategy(BaseStrategy):

    def __init__(self, config: StrategyConfig = None):
        if config is None:
            config = StrategyConfig(name="EMA_RSI")
        super().__init__(config)

        # Extract parameters with defaults
        self.ema_fast      = int(config.get("ema_fast", 9))
        self.ema_slow      = int(config.get("ema_slow", 21))
        self.rsi_period    = int(config.get("rsi_period", 14))
        self.rsi_overbought= float(config.get("rsi_overbought", 70.0))
        self.rsi_oversold  = float(config.get("rsi_oversold", 30.0))

        self._logger.info(
            f"EmaRsiStrategy initialized: "
            f"EMA({self.ema_fast}/{self.ema_slow}), "
            f"RSI({self.rsi_period}), "
            f"OB/OS={self.rsi_overbought}/{self.rsi_oversold}"
        )

    def get_min_required_bars(self) -> int:
        """Need enough bars for the slowest indicator + 1 for crossover detection."""
        return max(self.ema_slow, self.rsi_period) + 5

    def _compute_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Add EMA and RSI columns to the DataFrame.
        Returns df with additional columns: ema_fast, ema_slow, rsi
        """
        df = df.copy()
        close = df["close"]

        # EMA using pandas ewm (exponential weighted moving average)
        df["ema_fast"] = close.ewm(span=self.ema_fast, adjust=False).mean()
        df["ema_slow"] = close.ewm(span=self.ema_slow, adjust=False).mean()

        # RSI calculation (manual, avoids heavy ta import for simple case)
        delta = close.diff()
        gain = delta.clip(lower=0)
        loss = (-delta).clip(lower=0)
        avg_gain = gain.ewm(com=self.rsi_period - 1, min_periods=self.rsi_period).mean()
        avg_loss = loss.ewm(com=self.rsi_period - 1, min_periods=self.rsi_period).mean()
        rs = avg_gain / avg_loss.replace(0, np.nan)
        df["rsi"] = 100 - (100 / (1 + rs))

        return df

    def generate_signal(self, df: pd.DataFrame, symbol: str) -> TradeSignal:
        """
        Main signal generation logic.
        Returns BUY, SELL, or HOLD signal.
        """
        if not self._validate_df(df, symbol):
            return self._make_hold_signal(symbol, reason="Insufficient data")

        df = self._compute_indicators(df)

        # Use last two rows to detect crossover (current and previous bar)
        curr = df.iloc[-1]
        prev = df.iloc[-2]

        current_price = float(curr["close"])
        rsi           = float(curr["rsi"]) if not pd.isna(curr["rsi"]) else 50.0
        ema_fast_now  = float(curr["ema_fast"])
        ema_slow_now  = float(curr["ema_slow"])
        ema_fast_prev = float(prev["ema_fast"])
        ema_slow_prev = float(prev["ema_slow"])

        # ── Crossover Detection ───────────────────────────────────────────
        bullish_cross = (ema_fast_prev <= ema_slow_prev) and (ema_fast_now > ema_slow_now)
        bearish_cross = (ema_fast_prev >= ema_slow_prev) and (ema_fast_now < ema_slow_now)

        # ── Signal Determination ──────────────────────────────────────────
        if bullish_cross and rsi < self.rsi_overbought:
            reason = (
                f"EMA{self.ema_fast} crossed above EMA{self.ema_slow}, "
                f"RSI={rsi:.1f} < {self.rsi_overbought}"
            )
            self._logger.info(f"[{symbol}] BUY signal — {reason}")
            return TradeSignal(
                symbol=symbol,
                signal=SignalType.BUY,
                strategy_name=self.name,
                timeframe=self.config.timeframe,
                timestamp=time.time(),
                confidence=min(1.0, (self.rsi_overbought - rsi) / self.rsi_overbought),
                price=current_price,
                reason=reason,
                ema_fast=ema_fast_now,
                ema_slow=ema_slow_now,
                rsi=rsi,
            )

        if bearish_cross and rsi > self.rsi_oversold:
            reason = (
                f"EMA{self.ema_fast} crossed below EMA{self.ema_slow}, "
                f"RSI={rsi:.1f} > {self.rsi_oversold}"
            )
            self._logger.info(f"[{symbol}] SELL signal — {reason}")
            return TradeSignal(
                symbol=symbol,
                signal=SignalType.SELL,
                strategy_name=self.name,
                timeframe=self.config.timeframe,
                timestamp=time.time(),
                confidence=min(1.0, (rsi - self.rsi_oversold) / (100 - self.rsi_oversold)),
                price=current_price,
                reason=reason,
                ema_fast=ema_fast_now,
                ema_slow=ema_slow_now,
                rsi=rsi,
            )

        # ── No Signal ─────────────────────────────────────────────────────
        trend = "bullish" if ema_fast_now > ema_slow_now else "bearish"
        reason = f"No crossover | EMA trend: {trend} | RSI={rsi:.1f}"
        return TradeSignal(
            symbol=symbol,
            signal=SignalType.HOLD,
            strategy_name=self.name,
            timeframe=self.config.timeframe,
            timestamp=time.time(),
            price=current_price,
            reason=reason,
            ema_fast=ema_fast_now,
            ema_slow=ema_slow_now,
            rsi=rsi,
        )

    def compute_for_chart(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Public method used by the chart panel to get indicator values
        for the entire historical DataFrame (for plotting).
        Returns df with ema_fast, ema_slow, rsi columns added.
        """
        if df is None or df.empty:
            return df
        return self._compute_indicators(df)
