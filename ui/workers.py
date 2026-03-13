"""
ui/workers.py
──────────────
QThread worker classes for all background tasks.

PyQt5 Thread Safety Rules (critical — read before modifying):
1. NEVER call any QWidget method from a QThread.run()
2. ONLY communicate from thread → UI via pyqtSignal.emit()
3. Signals are thread-safe and automatically queued cross-thread
4. Import from PyQt5 ONLY in this file and ui/ modules
5. Worker objects should NOT hold references to QWidget objects

Workers in this file:
- BotWorker:      Main trading loop (polling every N seconds)
- BacktestWorker: Runs backtest in background, emits progress + result
- DataFetchWorker: Fetches OHLCV data for chart display
- PricePollWorker: Lightweight price polling for Market Watch table
"""

import time
import traceback
from typing import Optional

from PyQt5.QtCore import QThread, pyqtSignal, QObject
from utils.logger import get_logger

logger = get_logger(__name__)


# ── 1. Bot Main Loop Worker ───────────────────────────────────────────────────

class BotWorker(QThread):
    """
    Runs the main trading loop in a background thread.
    Emits signals on each cycle for the UI to update.
    
    Usage:
        worker = BotWorker(bot_service, interval_seconds=60)
        worker.cycle_complete.connect(self.on_cycle_data)
        worker.error_occurred.connect(self.on_error)
        worker.start()
        # To stop: worker.stop(); worker.wait()
    """
    cycle_complete = pyqtSignal(dict)     # Emits cycle summary dict
    signal_generated = pyqtSignal(object) # Emits TradeSignal
    error_occurred = pyqtSignal(str)

    def __init__(self, bot_service, interval_seconds: int = 60, parent=None):
        super().__init__(parent)
        self._service = bot_service
        self._interval = interval_seconds
        self._running = False

    def run(self):
        """Main thread loop. Calls bot_service.run_one_cycle() every interval."""
        self._running = True
        logger.info(f"BotWorker started (interval={self._interval}s)")

        while self._running:
            try:
                summary = self._service.run_one_cycle()
                if summary:
                    self.cycle_complete.emit(summary)
                    if summary.get("latest_signal"):
                        self.signal_generated.emit(summary["latest_signal"])

                # Sleep in small increments to allow clean shutdown
                for _ in range(self._interval * 10):
                    if not self._running:
                        break
                    time.sleep(0.1)

            except Exception as e:
                error_msg = f"BotWorker error: {e}\n{traceback.format_exc()}"
                logger.error(error_msg)
                self.error_occurred.emit(str(e))
                time.sleep(5)  # Back off before retry

        logger.info("BotWorker stopped")

    def stop(self):
        """Signal the worker to stop. Call worker.wait() after to ensure clean exit."""
        self._running = False
        if self._service:
            self._service.stop()


# ── 2. Backtest Worker ────────────────────────────────────────────────────────

class BacktestWorker(QThread):
    """
    Runs a complete backtest in background.
    Emits progress (0-100) and the final BacktestResult.
    
    Usage:
        worker = BacktestWorker(bot_service, symbol, timeframe, start, end)
        worker.progress.connect(self.progress_bar.setValue)
        worker.result_ready.connect(self.on_backtest_done)
        worker.start()
    """
    progress    = pyqtSignal(int)      # 0–100
    result_ready = pyqtSignal(object)  # BacktestResult
    error_occurred = pyqtSignal(str)

    def __init__(
        self, bot_service, symbol: str, timeframe: str,
        start: str, end: str, strategy_params: dict = None,
        parent=None
    ):
        super().__init__(parent)
        self._service = bot_service
        self._symbol = symbol
        self._timeframe = timeframe
        self._start = start
        self._end = end
        self._params = strategy_params or {}

    def run(self):
        logger.info(f"BacktestWorker started: {self._symbol} {self._timeframe}")
        try:
            result = self._service.run_backtest(
                symbol=self._symbol,
                timeframe=self._timeframe,
                start=self._start,
                end=self._end,
                strategy_params=self._params,
                progress_callback=self._emit_progress,
            )
            self.result_ready.emit(result)
        except Exception as e:
            error_msg = f"Backtest failed: {e}\n{traceback.format_exc()}"
            logger.error(error_msg)
            self.error_occurred.emit(str(e))

    def _emit_progress(self, pct: int):
        # This is called from within run() in the worker thread — safe to emit signal
        self.progress.emit(pct)


# ── 3. Chart Data Fetch Worker ────────────────────────────────────────────────

class DataFetchWorker(QThread):
    """
    Fetches OHLCV data for the chart panel without blocking the UI.
    Also computes indicator values for plotting.
    
    Emits (df_with_indicators, symbol) when done.
    """
    data_ready     = pyqtSignal(object, str)  # (DataFrame, symbol)
    error_occurred = pyqtSignal(str)

    def __init__(
        self, data_manager, strategy,
        symbol: str, timeframe: str = "1h", limit: int = 300,
        parent=None
    ):
        super().__init__(parent)
        self._dm = data_manager
        self._strategy = strategy
        self._symbol = symbol
        self._timeframe = timeframe
        self._limit = limit

    def run(self):
        try:
            df = self._dm.fetch_ohlcv(
                self._symbol, self._timeframe, self._limit, use_cache=False
            )
            if df.empty:
                self.error_occurred.emit(f"No data for {self._symbol}")
                return

            # Add indicators if strategy supports it
            if hasattr(self._strategy, "compute_for_chart") and self._strategy:
                df = self._strategy.compute_for_chart(df)

            self.data_ready.emit(df, self._symbol)

        except Exception as e:
            error_msg = f"DataFetch error for {self._symbol}: {e}"
            logger.error(error_msg)
            self.error_occurred.emit(str(e))


# ── 4. Price Poll Worker ──────────────────────────────────────────────────────

class PricePollWorker(QThread):
    """
    Lightweight price polling for Market Watch table.
    Polls all watchlist symbols every N seconds.
    Emits a dict of {symbol: price} on each poll.
    """
    prices_updated = pyqtSignal(dict)    # {symbol: float}
    error_occurred  = pyqtSignal(str)

    def __init__(self, data_manager, symbols: list[str], interval: int = 30, parent=None):
        super().__init__(parent)
        self._dm = data_manager
        self._symbols = symbols
        self._interval = interval
        self._running = False

    def run(self):
        self._running = True
        while self._running:
            try:
                prices = self._dm.get_multiple_prices(self._symbols)
                self.prices_updated.emit(prices)
            except Exception as e:
                self.error_occurred.emit(str(e))

            for _ in range(self._interval * 10):
                if not self._running:
                    break
                time.sleep(0.1)

    def stop(self):
        self._running = False

    def update_symbols(self, symbols: list[str]):
        """Hot-update the symbol list without restarting the thread."""
        self._symbols = symbols
