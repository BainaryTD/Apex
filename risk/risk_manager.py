"""
risk/risk_manager.py
─────────────────────
Risk Management module. Validates trade signals before execution
and calculates position sizing.

Responsibilities:
1. Check if a new trade is allowed (max positions, daily loss, drawdown)
2. Calculate position size based on risk % per trade
3. Compute stop loss and take profit price levels
4. Monitor max drawdown protection

The execution layer ALWAYS calls RiskManager.check_signal() before
placing any order. If result is not ALLOWED, the trade is blocked.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional
import math

from core.signal_model import TradeSignal, Order
from core.enums import RiskCheckResult, Side, OrderType
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class RiskConfig:
    """All risk parameters — loaded from DB settings on startup."""
    initial_capital: float = 10_000.0
    risk_per_trade: float = 1.0          # % of capital to risk per trade
    stop_loss_pct: float = 2.0           # % from entry to stop loss
    take_profit_pct: float = 4.0         # % from entry to take profit
    max_open_positions: int = 5
    max_daily_loss_pct: float = 5.0      # Stop all trading if daily loss > X%
    max_drawdown_pct: float = 15.0       # Stop trading if total drawdown > X%
    fee_rate: float = 0.001              # 0.1% fee per trade (MVP default)


@dataclass
class RiskCheckReport:
    """Result of a risk check with details for logging."""
    result: RiskCheckResult
    message: str
    allowed_qty: float = 0.0
    suggested_stop_loss: float = 0.0
    suggested_take_profit: float = 0.0


class RiskManager:
    """
    Stateful risk manager. Tracks current exposure to enforce limits.
    Must be updated as positions open/close.
    """

    def __init__(self, config: RiskConfig = None):
        self.config = config or RiskConfig()
        self._current_capital = self.config.initial_capital
        self._peak_capital = self.config.initial_capital
        self._daily_pnl = 0.0           # Resets at midnight
        self._daily_reset_date = datetime.now().date()
        self._open_position_count = 0

        logger.info(
            f"RiskManager initialized: capital={self.config.initial_capital}, "
            f"risk={self.config.risk_per_trade}%, "
            f"max_pos={self.config.max_open_positions}"
        )

    # ── Public API ────────────────────────────────────────────────────────────

    def check_signal(
        self,
        signal: TradeSignal,
        current_price: float,
        open_position_count: int,
    ) -> RiskCheckReport:
        """
        Validate whether a trade signal can be executed.
        
        Args:
            signal:               The TradeSignal to validate
            current_price:        Current market price
            open_position_count:  Number of currently open positions
        
        Returns:
            RiskCheckReport with result and suggested SL/TP/qty
        """
        self._refresh_daily_reset()

        # 1. Max open positions check
        if open_position_count >= self.config.max_open_positions:
            return RiskCheckReport(
                result=RiskCheckResult.BLOCKED_MAX_POSITIONS,
                message=f"Max positions reached ({open_position_count}/{self.config.max_open_positions})",
            )

        # 2. Daily loss limit check
        daily_loss_limit = self.config.initial_capital * (self.config.max_daily_loss_pct / 100)
        if self._daily_pnl <= -daily_loss_limit:
            return RiskCheckReport(
                result=RiskCheckResult.BLOCKED_DAILY_LOSS,
                message=f"Daily loss limit hit: {self._daily_pnl:.2f} ≤ -{daily_loss_limit:.2f}",
            )

        # 3. Max drawdown check
        drawdown_pct = self._calculate_drawdown_pct()
        if drawdown_pct >= self.config.max_drawdown_pct:
            return RiskCheckReport(
                result=RiskCheckResult.BLOCKED_MAX_DRAWDOWN,
                message=f"Max drawdown reached: {drawdown_pct:.1f}% ≥ {self.config.max_drawdown_pct}%",
            )

        # 4. Calculate position size
        qty = self.calculate_position_size(current_price)
        if qty <= 0:
            return RiskCheckReport(
                result=RiskCheckResult.BLOCKED_INVALID_SIZE,
                message=f"Calculated qty is 0 at price {current_price}",
            )

        # 5. Calculate SL/TP levels
        sl, tp = self.calculate_sl_tp(signal.signal.value, current_price)

        return RiskCheckReport(
            result=RiskCheckResult.ALLOWED,
            message="Risk check passed",
            allowed_qty=qty,
            suggested_stop_loss=sl,
            suggested_take_profit=tp,
        )

    def calculate_position_size(self, entry_price: float) -> float:
        """
        Position sizing using Fixed Fractional method:
        position_value = capital × (risk_pct / 100) / (stop_loss_pct / 100)
        qty = position_value / entry_price
        
        Example: $10,000 capital, 1% risk, 2% SL → risk $100 on this trade
        qty = ($100 / 0.02) / entry_price = $5,000 / entry_price
        """
        if entry_price <= 0:
            return 0.0

        risk_amount = self._current_capital * (self.config.risk_per_trade / 100)
        stop_pct    = self.config.stop_loss_pct / 100

        if stop_pct <= 0:
            return 0.0

        position_value = risk_amount / stop_pct
        qty = position_value / entry_price

        # Round down to avoid over-sizing (conservative)
        # Use 6 decimal places for crypto, 2 for stocks
        if entry_price < 100:
            qty = math.floor(qty * 1_000_000) / 1_000_000
        elif entry_price < 10_000:
            qty = math.floor(qty * 10_000) / 10_000
        else:
            qty = math.floor(qty * 100) / 100

        return max(qty, 0.0)

    def calculate_sl_tp(self, side: str, entry_price: float) -> tuple[float, float]:
        """
        Calculate absolute Stop Loss and Take Profit price levels.
        
        Returns: (stop_loss_price, take_profit_price)
        """
        sl_pct = self.config.stop_loss_pct / 100
        tp_pct = self.config.take_profit_pct / 100

        if side == "BUY":
            stop_loss   = entry_price * (1 - sl_pct)
            take_profit = entry_price * (1 + tp_pct)
        else:  # SELL / SHORT
            stop_loss   = entry_price * (1 + sl_pct)
            take_profit = entry_price * (1 - tp_pct)

        return round(stop_loss, 8), round(take_profit, 8)

    # ── State Update Methods (called by execution layer) ──────────────────────

    def on_trade_opened(self, pnl_change: float = 0.0):
        self._open_position_count += 1

    def on_trade_closed(self, realized_pnl: float):
        """Update capital and PnL tracking when a trade closes."""
        self._open_position_count = max(0, self._open_position_count - 1)
        self._current_capital += realized_pnl
        self._daily_pnl += realized_pnl

        # Update peak for drawdown calculation
        if self._current_capital > self._peak_capital:
            self._peak_capital = self._current_capital

        logger.debug(
            f"Trade closed: PnL={realized_pnl:.2f}, "
            f"Capital={self._current_capital:.2f}, "
            f"Daily PnL={self._daily_pnl:.2f}"
        )

    def update_capital(self, new_capital: float):
        """Sync capital from portfolio (e.g. on startup)."""
        self._current_capital = new_capital
        if new_capital > self._peak_capital:
            self._peak_capital = new_capital

    # ── Internal Helpers ──────────────────────────────────────────────────────

    def _calculate_drawdown_pct(self) -> float:
        if self._peak_capital <= 0:
            return 0.0
        return ((self._peak_capital - self._current_capital) / self._peak_capital) * 100

    def _refresh_daily_reset(self):
        today = datetime.now().date()
        if today != self._daily_reset_date:
            self._daily_pnl = 0.0
            self._daily_reset_date = today
            logger.info("Daily PnL counter reset")

    # ── Properties for UI display ─────────────────────────────────────────────

    @property
    def current_capital(self) -> float:
        return self._current_capital

    @property
    def current_drawdown_pct(self) -> float:
        return self._calculate_drawdown_pct()

    @property
    def daily_pnl(self) -> float:
        return self._daily_pnl

    def update_config(self, config: RiskConfig):
        """Hot-reload risk config (when user saves settings)."""
        self.config = config
        logger.info(f"RiskManager config updated: {config}")
