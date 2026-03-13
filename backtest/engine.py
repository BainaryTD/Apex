"""
backtest/engine.py
───────────────────
Backtesting engine that replays historical OHLCV data through the
strategy and execution logic to measure historical performance.

Design:
- Runs in isolation from the live bot (no shared state)
- Simulates bar-by-bar: each candle is fed to the strategy
- Includes fee, slippage, and spread simulation
- Returns a BacktestResult with full trade log + metrics

This is run in a QThread worker (never blocks the UI).
"""

import time
import math
import numpy as np
import pandas as pd
from dataclasses import dataclass, field
from typing import Optional, Callable

from strategies.base_strategy import BaseStrategy
from backtest.metrics import compute_metrics, BacktestMetrics
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class BacktestConfig:
    """All parameters for a single backtest run."""
    symbol: str
    timeframe: str = "1h"
    start_date: str = ""              # 'YYYY-MM-DD'
    end_date:   str = ""
    initial_capital: float = 10_000.0
    fee_rate:   float = 0.001         # 0.1%
    slippage_pct: float = 0.0005      # 0.05%
    stop_loss_pct: float = 2.0
    take_profit_pct: float = 4.0
    risk_per_trade: float = 1.0


@dataclass
class BacktestTrade:
    """Single trade record within a backtest."""
    symbol: str
    side: str
    entry_bar: int
    exit_bar: int
    entry_price: float
    exit_price: float
    qty: float
    fee: float
    pnl: float
    exit_reason: str        # 'signal', 'stop_loss', 'take_profit', 'end_of_data'
    entry_time: int = 0     # timestamp ms
    exit_time: int = 0


@dataclass
class BacktestResult:
    """Complete result of a backtest run."""
    config: BacktestConfig
    trades: list[BacktestTrade] = field(default_factory=list)
    equity_curve: list[float] = field(default_factory=list)
    equity_timestamps: list[int] = field(default_factory=list)
    metrics: Optional[BacktestMetrics] = None
    duration_seconds: float = 0.0
    error: str = ""

    @property
    def success(self) -> bool:
        return not self.error


class BacktestEngine:
    """
    Event-driven backtesting engine.
    
    Usage:
        engine = BacktestEngine(strategy, config)
        result = engine.run(df)
    """

    def __init__(
        self,
        strategy: BaseStrategy,
        config: BacktestConfig,
        progress_callback: Optional[Callable[[int], None]] = None,
    ):
        self.strategy = strategy
        self.config = config
        self._progress_cb = progress_callback   # Called with % complete (0-100)

    def run(self, df: pd.DataFrame) -> BacktestResult:
        """
        Main backtest loop. Iterates bar by bar, feeds data to strategy,
        simulates execution, tracks equity.
        
        Args:
            df: Full historical OHLCV DataFrame (already fetched)
        
        Returns:
            BacktestResult with all trades and metrics
        """
        start_time = time.time()
        result = BacktestResult(config=self.config)

        if df is None or df.empty:
            result.error = "No data available for backtest"
            return result

        min_bars = self.strategy.get_min_required_bars()
        if len(df) < min_bars + 10:
            result.error = f"Not enough data: {len(df)} bars, need {min_bars + 10}"
            return result

        logger.info(
            f"[Backtest] Starting: {self.config.symbol} | "
            f"{self.config.timeframe} | {len(df)} bars"
        )

        capital = self.config.initial_capital
        cash = capital
        open_position = None       # type: Optional[dict]
        open_trade_id_in_bt = None

        equity_curve = [capital]
        equity_ts    = [int(df.iloc[0]["timestamp"]) if len(df) > 0 else 0]
        trades       = []

        total_bars = len(df)

        # ── Main Loop ─────────────────────────────────────────────────────
        for i in range(min_bars, total_bars):
            window = df.iloc[:i + 1]   # Feed up-to-current bar (no look-ahead)
            current_bar = df.iloc[i]
            current_price = float(current_bar["close"])
            current_ts    = int(current_bar["timestamp"])

            # ── Check SL/TP for open position ─────────────────────────────
            if open_position:
                high = float(current_bar["high"])
                low  = float(current_bar["low"])

                pos_side = open_position["side"]
                sl = open_position["stop_loss"]
                tp = open_position["take_profit"]
                entry = open_position["entry_price"]
                qty   = open_position["qty"]

                exit_price = None
                reason = ""

                if pos_side == "BUY":
                    if sl > 0 and low <= sl:
                        exit_price = sl
                        reason = "stop_loss"
                    elif tp > 0 and high >= tp:
                        exit_price = tp
                        reason = "take_profit"
                else:  # SHORT
                    if sl > 0 and high >= sl:
                        exit_price = sl
                        reason = "stop_loss"
                    elif tp > 0 and low <= tp:
                        exit_price = tp
                        reason = "take_profit"

                if exit_price:
                    pnl, fee, cash = self._close_trade(
                        open_position, exit_price, cash, reason, current_ts, trades
                    )
                    capital += pnl
                    open_position = None

            # ── Generate Signal ───────────────────────────────────────────
            if not open_position:
                from core.enums import SignalType
                signal = self.strategy.generate_signal(window, self.config.symbol)

                if signal.signal in (SignalType.BUY, SignalType.SELL):
                    fill_price, qty, sl, tp = self._calc_entry(
                        signal.signal.value, current_price
                    )
                    cost = fill_price * qty * (1 + self.config.fee_rate)

                    if cost <= cash and qty > 0:
                        cash -= cost
                        open_position = {
                            "side": signal.signal.value,
                            "entry_price": fill_price,
                            "qty": qty,
                            "stop_loss": sl,
                            "take_profit": tp,
                            "entry_bar": i,
                            "entry_time": current_ts,
                            "entry_fee": fill_price * qty * self.config.fee_rate,
                        }

            # ── Update equity curve ───────────────────────────────────────
            if open_position:
                pos = open_position
                if pos["side"] == "BUY":
                    unrealized = (current_price - pos["entry_price"]) * pos["qty"]
                else:
                    unrealized = (pos["entry_price"] - current_price) * pos["qty"]
                equity_curve.append(cash + pos["entry_price"] * pos["qty"] + unrealized)
            else:
                equity_curve.append(cash)
            equity_ts.append(current_ts)

            # ── Progress callback (for UI progress bar) ───────────────────
            if self._progress_cb and i % 100 == 0:
                pct = int((i / total_bars) * 100)
                self._progress_cb(pct)

        # ── Close any open position at end of data ────────────────────────
        if open_position:
            final_price = float(df.iloc[-1]["close"])
            final_ts    = int(df.iloc[-1]["timestamp"])
            pnl, fee, cash = self._close_trade(
                open_position, final_price, cash, "end_of_data", final_ts, trades
            )
            capital += pnl

        if self._progress_cb:
            self._progress_cb(100)

        result.trades = trades
        result.equity_curve = equity_curve
        result.equity_timestamps = equity_ts
        result.duration_seconds = time.time() - start_time
        result.metrics = compute_metrics(
            trades, equity_curve, self.config.initial_capital
        )

        logger.info(
            f"[Backtest] Done in {result.duration_seconds:.2f}s | "
            f"{len(trades)} trades | "
            f"PnL={result.metrics.total_pnl:+.2f} | "
            f"WinRate={result.metrics.win_rate:.1f}%"
        )
        return result

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _calc_entry(
        self, side: str, price: float
    ) -> tuple[float, float, float, float]:
        """Calculate fill price, qty, SL, TP."""
        slip = self.config.slippage_pct
        fill = price * (1 + slip) if side == "BUY" else price * (1 - slip)

        sl_pct = self.config.stop_loss_pct / 100
        tp_pct = self.config.take_profit_pct / 100

        if side == "BUY":
            sl = fill * (1 - sl_pct)
            tp = fill * (1 + tp_pct)
        else:
            sl = fill * (1 + sl_pct)
            tp = fill * (1 - tp_pct)

        # Simple % risk position sizing
        risk_amt = self.config.initial_capital * (self.config.risk_per_trade / 100)
        qty = (risk_amt / sl_pct) / fill if sl_pct > 0 else 0.0
        qty = max(0.0, qty)
        return fill, qty, sl, tp

    def _close_trade(
        self, pos: dict, exit_price: float, cash: float,
        reason: str, exit_ts: int, trades: list
    ) -> tuple[float, float, float]:
        """Close position and record trade. Returns (pnl, fee, new_cash)."""
        slip = self.config.slippage_pct
        fill = exit_price * (1 - slip) if pos["side"] == "BUY" \
               else exit_price * (1 + slip)

        qty = pos["qty"]
        fee = fill * qty * self.config.fee_rate
        entry_fee = pos.get("entry_fee", 0.0)

        if pos["side"] == "BUY":
            gross = (fill - pos["entry_price"]) * qty
        else:
            gross = (pos["entry_price"] - fill) * qty

        pnl = gross - fee - entry_fee

        # Return cash
        proceeds = pos["entry_price"] * qty + pnl
        cash += proceeds

        trades.append(BacktestTrade(
            symbol=self.config.symbol,
            side=pos["side"],
            entry_bar=pos["entry_bar"],
            exit_bar=len(trades),
            entry_price=pos["entry_price"],
            exit_price=fill,
            qty=qty,
            fee=fee + entry_fee,
            pnl=pnl,
            exit_reason=reason,
            entry_time=pos.get("entry_time", 0),
            exit_time=exit_ts,
        ))
        return pnl, fee, cash
