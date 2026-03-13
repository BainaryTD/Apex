"""
execution/paper_executor.py
────────────────────────────
Paper trading simulator. Fills orders instantly at current market price
(with optional slippage).

For live trading: create execution/live_executor.py implementing the same
BaseExecutor interface and swap it in bot_service.py.
"""

import time
import uuid
from typing import Optional

from core.signal_model import Order, Position, TradeRecord
from core.enums import Side, OrderStatus, TradeStatus, RiskCheckResult
from risk.risk_manager import RiskManager, RiskConfig
from utils.logger import get_logger

logger = get_logger(__name__)


class PaperExecutor:
    """
    Simulates order execution for paper trading.
    
    Fills market orders immediately at current price ± slippage.
    Tracks open positions and trade records in memory.
    Persists to database via repositories.
    """

    def __init__(
        self,
        risk_manager: RiskManager,
        initial_capital: float = 10_000.0,
        fee_rate: float = 0.001,
        slippage_pct: float = 0.0005,  # 0.05%
    ):
        self.risk_manager = risk_manager
        self.initial_capital = initial_capital
        self.available_cash = initial_capital
        self.fee_rate = fee_rate
        self.slippage_pct = slippage_pct

        # In-memory state (also persisted to DB)
        self._open_positions: dict[str, Position] = {}  # symbol → Position
        self._open_trade_ids: dict[str, int] = {}       # symbol → DB trade id
        self._closed_trades: list[TradeRecord] = []

        logger.info(
            f"PaperExecutor initialized: capital=${initial_capital:,.2f}, "
            f"fee={fee_rate*100:.2f}%, slippage={slippage_pct*100:.3f}%"
        )

    # ── Main Entry Point ──────────────────────────────────────────────────────

    def execute_signal(self, signal, current_price: float) -> Optional[Order]:
        """
        Process a trade signal from the strategy.
        Called by BotEngine after risk check passes.
        
        Args:
            signal:        TradeSignal (BUY or SELL)
            current_price: Current market price
        
        Returns:
            Order if filled, None if blocked
        """
        from core.enums import SignalType

        # Check risk
        check = self.risk_manager.check_signal(
            signal, current_price, len(self._open_positions)
        )

        if check.result != RiskCheckResult.ALLOWED:
            logger.warning(f"[{signal.symbol}] Order blocked: {check.message}")
            return None

        # Check if we already have a position in this symbol
        existing = self._open_positions.get(signal.symbol)

        if signal.signal == SignalType.BUY:
            if existing:
                logger.debug(f"[{signal.symbol}] Already in position, skip BUY")
                return None
            return self._open_position(
                signal.symbol, Side.BUY, check.allowed_qty, current_price,
                check.suggested_stop_loss, check.suggested_take_profit,
                signal.strategy_name
            )

        elif signal.signal == SignalType.SELL:
            if existing and existing.side == Side.BUY:
                # Close the existing long position
                return self._close_position(signal.symbol, current_price, "Signal SELL")
            elif not existing:
                logger.debug(f"[{signal.symbol}] No position to close on SELL signal")
            return None

        return None

    def check_stop_loss_take_profit(self, symbol: str, current_price: float) -> Optional[Order]:
        """
        Called each polling cycle to check if SL/TP was hit.
        Returns a filled close order if triggered, else None.
        """
        pos = self._open_positions.get(symbol)
        if not pos:
            return None

        pos.current_price = current_price

        reason = None
        if pos.should_stop_loss():
            reason = "StopLoss triggered"
        elif pos.should_take_profit():
            reason = "TakeProfit triggered"

        if reason:
            logger.info(f"[{symbol}] {reason} at {current_price:.4f}")
            return self._close_position(symbol, current_price, reason)

        return None

    # ── Internal Methods ──────────────────────────────────────────────────────

    def _open_position(
        self, symbol: str, side: Side, qty: float, price: float,
        stop_loss: float, take_profit: float, strategy_name: str
    ) -> Order:
        """Simulate opening a position."""
        # Apply slippage (adverse)
        fill_price = price * (1 + self.slippage_pct) if side == Side.BUY \
                     else price * (1 - self.slippage_pct)
        fee = fill_price * qty * self.fee_rate
        cost = fill_price * qty + fee

        if cost > self.available_cash:
            # Reduce qty to fit available cash
            max_qty = (self.available_cash * 0.99) / (fill_price * (1 + self.fee_rate))
            if max_qty <= 0:
                logger.warning(f"[{symbol}] Insufficient cash: ${self.available_cash:.2f}")
                return None
            qty = max_qty
            fee = fill_price * qty * self.fee_rate
            cost = fill_price * qty + fee

        self.available_cash -= cost
        now = time.time()

        position = Position(
            symbol=symbol, side=side, qty=qty, avg_entry=fill_price,
            current_price=fill_price, stop_loss=stop_loss, take_profit=take_profit,
            strategy_name=strategy_name, opened_at=now,
        )
        self._open_positions[symbol] = position
        self.risk_manager.on_trade_opened()

        # Persist to DB
        try:
            from database import position_repo, trade_repo
            from core.signal_model import TradeRecord
            record = TradeRecord(
                symbol=symbol, strategy_name=strategy_name, side=side,
                qty=qty, entry_price=fill_price, exit_price=0.0,
                entry_time=now, exit_time=0.0, stop_loss=stop_loss,
                take_profit=take_profit, fee=fee, mode="PAPER",
            )
            db_id = trade_repo.insert_trade(record)
            self._open_trade_ids[symbol] = db_id
            position_repo.upsert_position(
                symbol, side.value, qty, fill_price, stop_loss, take_profit, strategy_name, fill_price
            )
        except Exception as e:
            logger.error(f"DB persist error on open: {e}")

        order = Order(
            symbol=symbol, side=side, qty=qty, filled_price=fill_price,
            stop_loss=stop_loss, take_profit=take_profit, fee=fee,
            status=OrderStatus.FILLED, strategy_name=strategy_name,
            order_id=str(uuid.uuid4())[:8],
        )
        logger.info(
            f"[PAPER] OPENED {side.value} {qty:.6f} {symbol} @ {fill_price:.4f} "
            f"SL={stop_loss:.4f} TP={take_profit:.4f} Fee=${fee:.4f}"
        )
        return order

    def _close_position(self, symbol: str, exit_price: float, reason: str = "") -> Optional[Order]:
        """Simulate closing an existing position."""
        pos = self._open_positions.pop(symbol, None)
        if not pos:
            return None

        fill_price = exit_price * (1 - self.slippage_pct) if pos.side == Side.BUY \
                     else exit_price * (1 + self.slippage_pct)
        fee = fill_price * pos.qty * self.fee_rate
        now = time.time()

        if pos.side == Side.BUY:
            gross_pnl = (fill_price - pos.avg_entry) * pos.qty
        else:
            gross_pnl = (pos.avg_entry - fill_price) * pos.qty
        pnl = gross_pnl - fee

        # Return proceeds to cash
        self.available_cash += (pos.avg_entry * pos.qty) + pnl
        self.risk_manager.on_trade_closed(pnl)

        # ── Update DB ────────────────────────────────────────────────────
        try:
            from database import position_repo, trade_repo
            position_repo.delete_position(symbol)
            db_id = self._open_trade_ids.pop(symbol, None)
            if db_id:
                trade_repo.close_trade(db_id, fill_price, now, pnl, fee)
        except Exception as e:
            logger.error(f"DB persist error on close: {e}")

        order = Order(
            symbol=symbol, side=Side.SELL if pos.side == Side.BUY else Side.BUY,
            qty=pos.qty, filled_price=fill_price, fee=fee,
            status=OrderStatus.FILLED, notes=reason,
            order_id=str(uuid.uuid4())[:8],
        )
        logger.info(
            f"[PAPER] CLOSED {symbol} @ {fill_price:.4f} | "
            f"PnL=${pnl:+.2f} ({(pnl/(pos.avg_entry*pos.qty))*100:+.2f}%) | {reason}"
        )
        return order

    # ── Portfolio State ───────────────────────────────────────────────────────

    def get_open_positions(self) -> list[Position]:
        return list(self._open_positions.values())

    def get_total_unrealized_pnl(self, prices: dict[str, float] = None) -> float:
        total = 0.0
        for symbol, pos in self._open_positions.items():
            price = (prices or {}).get(symbol, pos.current_price)
            pos.current_price = price
            total += pos.unrealized_pnl
        return total

    def get_portfolio_summary(self) -> dict:
        total_value = self.available_cash + sum(
            p.market_value for p in self._open_positions.values()
        )
        return {
            "available_cash": self.available_cash,
            "initial_capital": self.initial_capital,
            "total_value": total_value,
            "total_pnl": total_value - self.initial_capital,
            "total_pnl_pct": ((total_value - self.initial_capital) / self.initial_capital) * 100,
            "open_positions": len(self._open_positions),
        }
