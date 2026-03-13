"""
services/bot_service.py
────────────────────────
Bot orchestration service. The central coordinator between:
- Strategy (what to do)
- RiskManager (whether to do it)
- Executor (how to do it)
- DataManager (market data)

The UI talks to BotService exclusively, never to the layers below.
BotService runs the bot loop in a QThread (see ui/workers.py).

Design: BotService is NOT a QObject — it's a plain Python class.
Threading is handled by the BotWorker QThread wrapper.
"""

import time
from typing import Optional, Callable
from datetime import datetime

from config.settings import AppSettings
from core.enums import BotMode, BotStatus, SignalType
from core.signal_model import TradeSignal
from data.data_manager import DataManager
from strategies.base_strategy import BaseStrategy
from strategies.strategy_factory import create_strategy
from risk.risk_manager import RiskManager, RiskConfig
from execution.paper_executor import PaperExecutor
from utils.logger import get_logger

logger = get_logger(__name__)


class BotService:
    """
    Stateful bot service. One instance per application.
    
    The UI creates this once and keeps a reference.
    BotWorker (QThread) calls run_one_cycle() in a loop.
    """

    def __init__(self, settings: AppSettings, data_manager: DataManager):
        self.settings = settings
        self.data_manager = data_manager

        self._mode = BotMode.IDLE
        self._status = BotStatus.STOPPED
        self._running = False

        # Component instances (created when bot starts)
        self._strategy: Optional[BaseStrategy] = None
        self._risk_manager: Optional[RiskManager] = None
        self._executor: Optional[PaperExecutor] = None

        # Watched symbols (from settings)
        self._symbols: list[str] = []
        self._timeframe: str = settings.default_timeframe

        # Latest signal (for UI display)
        self._latest_signal: Optional[TradeSignal] = None

        # Callbacks (set by UI layer to receive updates)
        self.on_signal: Optional[Callable[[TradeSignal], None]] = None
        self.on_cycle_complete: Optional[Callable[[dict], None]] = None
        self.on_error: Optional[Callable[[str], None]] = None

        logger.info("BotService initialized")

    # ── Bot Lifecycle ─────────────────────────────────────────────────────────

    def start(self, mode: BotMode = BotMode.PAPER) -> bool:
        """
        Start the bot. Initializes all components with current settings.
        Called from UI thread; actual loop runs in BotWorker thread.
        
        Returns:
            True if started successfully
        """
        if self._running:
            logger.warning("Bot already running")
            return False

        try:
            self._mode = mode
            self._status = BotStatus.STARTING
            self._setup_components()
            self._running = True
            self._status = BotStatus.RUNNING
            logger.info(f"Bot started in {mode.value} mode | Symbols: {self._symbols}")
            return True

        except Exception as e:
            self._status = BotStatus.ERROR
            logger.error(f"Bot start failed: {e}")
            if self.on_error:
                self.on_error(str(e))
            return False

    def stop(self):
        """Signal the bot to stop. The running loop will exit on next check."""
        if not self._running:
            return
        self._running = False
        self._status = BotStatus.STOPPING
        logger.info("Bot stopping...")

    def is_running(self) -> bool:
        return self._running

    @property
    def mode(self) -> BotMode:
        return self._mode

    @property
    def status(self) -> BotStatus:
        return self._status

    @property
    def latest_signal(self) -> Optional[TradeSignal]:
        return self._latest_signal

    # ── Main Cycle ────────────────────────────────────────────────────────────

    def run_one_cycle(self) -> dict:
        """
        Execute one polling cycle for all watched symbols.
        Called repeatedly by BotWorker QThread.
        
        Returns dict with cycle summary (for UI update).
        Thread safety: Runs in background thread. Emits signals to UI via callbacks.
        """
        if not self._running:
            return {}

        cycle_results = {}
        prices = {}

        for symbol in self._symbols:
            try:
                result = self._process_symbol(symbol)
                cycle_results[symbol] = result
                prices[symbol] = result.get("price", 0.0)
            except Exception as e:
                logger.error(f"Cycle error for {symbol}: {e}")
                if self.on_error:
                    self.on_error(f"[{symbol}] {e}")

        # Update executor with latest prices for PnL
        if self._executor:
            self._executor.get_total_unrealized_pnl(prices)

        summary = self._build_cycle_summary(cycle_results, prices)

        if self.on_cycle_complete:
            self.on_cycle_complete(summary)

        return summary

    # ── Internal ──────────────────────────────────────────────────────────────

    def _setup_components(self):
        """Initialize all trading components from current settings."""
        from database.settings_repo import get_all_settings, get_float, get_int, get_setting

        db_settings = get_all_settings()

        # Strategy
        strategy_name = db_settings.get("strategy_name", "EMA_RSI")
        params = {
            "ema_fast":       int(db_settings.get("ema_fast", self.settings.ema_fast)),
            "ema_slow":       int(db_settings.get("ema_slow", self.settings.ema_slow)),
            "rsi_period":     int(db_settings.get("rsi_period", self.settings.rsi_period)),
            "rsi_overbought": float(db_settings.get("rsi_overbought", self.settings.rsi_overbought)),
            "rsi_oversold":   float(db_settings.get("rsi_oversold", self.settings.rsi_oversold)),
        }
        self._strategy = create_strategy(strategy_name, params, self._timeframe)

        # Risk Manager
        risk_config = RiskConfig(
            initial_capital    = float(db_settings.get("initial_capital", self.settings.default_initial_capital)),
            risk_per_trade     = float(db_settings.get("risk_per_trade", self.settings.risk_per_trade)),
            stop_loss_pct      = float(db_settings.get("stop_loss_pct", self.settings.stop_loss_pct)),
            take_profit_pct    = float(db_settings.get("take_profit_pct", self.settings.take_profit_pct)),
            max_open_positions = int(db_settings.get("max_open_positions", self.settings.max_open_positions)),
            max_daily_loss_pct = float(db_settings.get("max_daily_loss_pct", self.settings.max_daily_loss_pct)),
            max_drawdown_pct   = float(db_settings.get("max_drawdown_pct", self.settings.max_drawdown_pct)),
            fee_rate           = float(db_settings.get("fee_rate", 0.001)),
        )
        self._risk_manager = RiskManager(risk_config)

        # Executor
        self._executor = PaperExecutor(
            risk_manager    = self._risk_manager,
            initial_capital = risk_config.initial_capital,
            fee_rate        = risk_config.fee_rate,
        )

        # Symbols to watch
        raw = db_settings.get("default_symbol", self.settings.default_symbol)
        self._symbols = [s.strip() for s in raw.split(",") if s.strip()]
        self._timeframe = db_settings.get("default_timeframe", self.settings.default_timeframe)

    def _process_symbol(self, symbol: str) -> dict:
        """Process one symbol: fetch data → generate signal → execute."""
        # Fetch OHLCV
        df = self.data_manager.fetch_ohlcv(symbol, self._timeframe, limit=300)
        if df.empty:
            return {"symbol": symbol, "price": 0.0, "signal": "ERROR", "reason": "No data"}

        # Current price
        current_price = float(df.iloc[-1]["close"])

        # Check SL/TP for open positions
        if self._executor:
            close_order = self._executor.check_stop_loss_take_profit(symbol, current_price)
            if close_order:
                logger.info(f"[{symbol}] Auto-closed: {close_order.notes}")

        # Generate signal
        signal = self._strategy.generate_signal(df, symbol)
        self._latest_signal = signal

        # Execute (paper mode only for MVP)
        executed_order = None
        if signal.is_actionable() and self._mode == BotMode.PAPER and self._executor:
            executed_order = self._executor.execute_signal(signal, current_price)

        if self.on_signal:
            self.on_signal(signal)

        return {
            "symbol": symbol,
            "price":  current_price,
            "signal": signal.signal.value,
            "reason": signal.reason,
            "rsi":    signal.rsi,
            "ema_fast": signal.ema_fast,
            "ema_slow": signal.ema_slow,
            "order": executed_order,
        }

    def _build_cycle_summary(self, cycle_results: dict, prices: dict) -> dict:
        """Build a summary dict for the UI dashboard update."""
        portfolio = {}
        if self._executor:
            portfolio = self._executor.get_portfolio_summary()

        return {
            "timestamp": time.time(),
            "mode": self._mode.value,
            "status": self._status.value,
            "cycle_results": cycle_results,
            "prices": prices,
            "portfolio": portfolio,
            "latest_signal": self._latest_signal,
        }

    # ── Backtest Facade ───────────────────────────────────────────────────────

    def run_backtest(
        self,
        symbol: str,
        timeframe: str,
        start: str,
        end: str,
        strategy_params: dict = None,
        progress_callback=None,
    ):
        """
        Run a backtest. Called from BacktestWorker QThread.
        Returns BacktestResult.
        """
        from backtest.engine import BacktestEngine, BacktestConfig
        from database.settings_repo import get_all_settings

        db_settings = get_all_settings()

        config = BacktestConfig(
            symbol=symbol,
            timeframe=timeframe,
            start_date=start,
            end_date=end,
            initial_capital=float(db_settings.get("initial_capital", 10_000.0)),
            fee_rate=float(db_settings.get("fee_rate", 0.001)),
            slippage_pct=float(db_settings.get("slippage_pct", 0.0005)),
            stop_loss_pct=float(db_settings.get("stop_loss_pct", 2.0)),
            take_profit_pct=float(db_settings.get("take_profit_pct", 4.0)),
            risk_per_trade=float(db_settings.get("risk_per_trade", 1.0)),
        )

        params = strategy_params or {}
        params.setdefault("ema_fast", int(db_settings.get("ema_fast", 9)))
        params.setdefault("ema_slow", int(db_settings.get("ema_slow", 21)))
        params.setdefault("rsi_period", int(db_settings.get("rsi_period", 14)))
        params.setdefault("rsi_overbought", float(db_settings.get("rsi_overbought", 70)))
        params.setdefault("rsi_oversold",   float(db_settings.get("rsi_oversold", 30)))

        strategy = create_strategy("EMA_RSI", params, timeframe)

        # Fetch data
        logger.info(f"[Backtest] Fetching data: {symbol} {timeframe} {start} → {end}")
        df = self.data_manager.fetch_ohlcv(symbol, timeframe, limit=5000, start=start, end=end, use_cache=False)

        engine = BacktestEngine(strategy, config, progress_callback)
        return engine.run(df)

    def get_portfolio_summary(self) -> dict:
        if self._executor:
            return self._executor.get_portfolio_summary()
        return {"available_cash": 0, "total_value": 0, "total_pnl": 0, "open_positions": 0}

    def get_open_positions(self) -> list:
        if self._executor:
            return self._executor.get_open_positions()
        return []
