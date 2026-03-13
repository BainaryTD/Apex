"""
backtest/metrics.py
────────────────────
Calculate performance metrics from a completed backtest.
All metrics are pure functions (no side effects).
"""

import math
import numpy as np
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from backtest.engine import BacktestTrade


@dataclass
class BacktestMetrics:
    total_trades: int = 0
    win_trades: int = 0
    loss_trades: int = 0
    win_rate: float = 0.0           # %
    total_pnl: float = 0.0
    total_pnl_pct: float = 0.0
    avg_win: float = 0.0
    avg_loss: float = 0.0
    profit_factor: float = 0.0      # gross_profit / gross_loss
    max_drawdown: float = 0.0       # max peak-to-trough in equity
    max_drawdown_pct: float = 0.0   # % version
    sharpe_ratio: float = 0.0       # annualized (assume daily returns)
    sortino_ratio: float = 0.0
    best_trade: float = 0.0
    worst_trade: float = 0.0
    avg_trade_pnl: float = 0.0
    total_fees: float = 0.0
    final_capital: float = 0.0


def compute_metrics(
    trades: list,
    equity_curve: list[float],
    initial_capital: float
) -> BacktestMetrics:
    """
    Compute all performance metrics from trade list and equity curve.
    
    Args:
        trades:          List of BacktestTrade
        equity_curve:    List of portfolio values per bar
        initial_capital: Starting capital
    
    Returns:
        BacktestMetrics dataclass with all stats
    """
    m = BacktestMetrics()
    m.final_capital = equity_curve[-1] if equity_curve else initial_capital

    if not trades:
        return m

    pnls = [t.pnl for t in trades]
    fees = [t.fee for t in trades]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p <= 0]

    m.total_trades  = len(trades)
    m.win_trades    = len(wins)
    m.loss_trades   = len(losses)
    m.win_rate      = (len(wins) / len(trades)) * 100 if trades else 0.0
    m.total_pnl     = sum(pnls)
    m.total_pnl_pct = (m.total_pnl / initial_capital) * 100
    m.avg_win       = sum(wins) / len(wins) if wins else 0.0
    m.avg_loss      = sum(losses) / len(losses) if losses else 0.0
    m.avg_trade_pnl = m.total_pnl / m.total_trades
    m.total_fees    = sum(fees)
    m.best_trade    = max(pnls) if pnls else 0.0
    m.worst_trade   = min(pnls) if pnls else 0.0

    # ── Profit Factor ─────────────────────────────────────────────────────
    gross_profit = sum(wins) if wins else 0.0
    gross_loss   = abs(sum(losses)) if losses else 0.0
    m.profit_factor = gross_profit / gross_loss if gross_loss > 0 else float("inf")

    # ── Max Drawdown ──────────────────────────────────────────────────────
    m.max_drawdown, m.max_drawdown_pct = _max_drawdown(equity_curve)

    # ── Sharpe / Sortino (simplified, bar-based returns) ──────────────────
    if len(equity_curve) > 1:
        eq = np.array(equity_curve, dtype=float)
        returns = np.diff(eq) / eq[:-1]
        returns = returns[np.isfinite(returns)]
        if len(returns) > 1:
            std = np.std(returns)
            if std > 0:
                # Annualise using sqrt(252) for daily, sqrt(8760) for hourly
                # Using sqrt(365) as a simple approximation
                m.sharpe_ratio = (np.mean(returns) / std) * math.sqrt(365)

            downside = returns[returns < 0]
            std_down = np.std(downside) if len(downside) > 1 else 0.0
            if std_down > 0:
                m.sortino_ratio = (np.mean(returns) / std_down) * math.sqrt(365)

    return m


def _max_drawdown(equity: list[float]) -> tuple[float, float]:
    """
    Calculate maximum peak-to-trough drawdown.
    Returns (absolute_drawdown, percentage_drawdown).
    """
    if not equity:
        return 0.0, 0.0

    eq = np.array(equity, dtype=float)
    peak = np.maximum.accumulate(eq)
    drawdown = peak - eq
    pct_drawdown = np.where(peak > 0, drawdown / peak * 100, 0.0)

    return float(np.max(drawdown)), float(np.max(pct_drawdown))
