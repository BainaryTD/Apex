"""
core/signal_model.py
─────────────────────
Data models (dataclasses) for signals, orders, and positions.
These are pure data containers with no business logic.

Rule: No PyQt5 imports here — these must be usable from any layer.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
import time

from core.enums import SignalType, Side, OrderType, OrderStatus, TradeStatus


# ── Trade Signal ──────────────────────────────────────────────────────────────

@dataclass
class TradeSignal:
    """
    Output from a Strategy indicating what action to take.
    Produced by: BaseStrategy.generate_signal()
    Consumed by: RiskManager, Execution layer
    """
    symbol: str
    signal: SignalType                  # BUY | SELL | HOLD
    strategy_name: str
    timeframe: str
    timestamp: float = field(default_factory=time.time)

    # Signal strength metadata
    confidence: float = 0.0            # 0.0 – 1.0
    price: float = 0.0                 # price at signal generation
    reason: str = ""                   # human-readable explanation

    # Indicator values at signal time
    ema_fast: Optional[float] = None
    ema_slow: Optional[float] = None
    rsi: Optional[float] = None

    def is_actionable(self) -> bool:
        return self.signal in (SignalType.BUY, SignalType.SELL)

    def __str__(self) -> str:
        return (
            f"[{self.signal.value}] {self.symbol} @ {self.price:.4f} "
            f"| Strategy: {self.strategy_name} | RSI: {self.rsi:.1f}"
            if self.rsi else
            f"[{self.signal.value}] {self.symbol} @ {self.price:.4f} "
            f"| Strategy: {self.strategy_name}"
        )


# ── Order ─────────────────────────────────────────────────────────────────────

@dataclass
class Order:
    """
    Represents a single order submitted to execution layer.
    For paper trading: simulated immediately at market price.
    For live trading: sent to broker API.
    """
    symbol: str
    side: Side
    order_type: OrderType = OrderType.MARKET
    qty: float = 0.0
    price: float = 0.0                 # 0 = market order
    stop_loss: float = 0.0
    take_profit: float = 0.0
    strategy_name: str = ""
    status: OrderStatus = OrderStatus.PENDING
    order_id: str = ""                 # broker-assigned ID
    filled_price: float = 0.0
    filled_qty: float = 0.0
    fee: float = 0.0
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    notes: str = ""

    def is_filled(self) -> bool:
        return self.status == OrderStatus.FILLED

    def is_active(self) -> bool:
        return self.status in (OrderStatus.PENDING, OrderStatus.OPEN, OrderStatus.PARTIAL)


# ── Position ──────────────────────────────────────────────────────────────────

@dataclass
class Position:
    """
    Represents an open position in the portfolio.
    Updated in real-time as prices change.
    """
    symbol: str
    side: Side
    qty: float
    avg_entry: float
    current_price: float = 0.0
    stop_loss: float = 0.0
    take_profit: float = 0.0
    strategy_name: str = ""
    opened_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    @property
    def unrealized_pnl(self) -> float:
        if self.side == Side.BUY:
            return (self.current_price - self.avg_entry) * self.qty
        else:  # SHORT
            return (self.avg_entry - self.current_price) * self.qty

    @property
    def unrealized_pnl_pct(self) -> float:
        if self.avg_entry == 0:
            return 0.0
        return (self.unrealized_pnl / (self.avg_entry * self.qty)) * 100

    @property
    def market_value(self) -> float:
        return self.current_price * self.qty

    def should_stop_loss(self) -> bool:
        if self.stop_loss <= 0:
            return False
        if self.side == Side.BUY:
            return self.current_price <= self.stop_loss
        return self.current_price >= self.stop_loss

    def should_take_profit(self) -> bool:
        if self.take_profit <= 0:
            return False
        if self.side == Side.BUY:
            return self.current_price >= self.take_profit
        return self.current_price <= self.take_profit


# ── Closed Trade Record ───────────────────────────────────────────────────────

@dataclass
class TradeRecord:
    """
    Historical record of a completed trade.
    Stored in database after position is closed.
    """
    symbol: str
    strategy_name: str
    side: Side
    qty: float
    entry_price: float
    exit_price: float
    entry_time: float
    exit_time: float
    stop_loss: float = 0.0
    take_profit: float = 0.0
    fee: float = 0.0
    mode: str = "PAPER"
    db_id: Optional[int] = None

    @property
    def pnl(self) -> float:
        if self.side == Side.BUY:
            raw = (self.exit_price - self.entry_price) * self.qty
        else:
            raw = (self.entry_price - self.exit_price) * self.qty
        return raw - self.fee

    @property
    def pnl_pct(self) -> float:
        cost = self.entry_price * self.qty
        if cost == 0:
            return 0.0
        return (self.pnl / cost) * 100

    @property
    def is_winner(self) -> bool:
        return self.pnl > 0

    @property
    def duration_hours(self) -> float:
        return (self.exit_time - self.entry_time) / 3600
