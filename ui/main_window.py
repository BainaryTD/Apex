"""
ui/main_window.py
──────────────────
QMainWindow — root UI container.

Layout:
  ┌── Sidebar (QVBoxLayout of nav buttons) ──────────────────────────┐
  │                                                                   │
  │  ○ Dashboard                    QStackedWidget (content area)    │
  │  ○ Market Watch                 ─────────────────────────────    │
  │  ○ Chart                        Screen 0: Dashboard              │
  │  ○ Strategy                     Screen 1: Market Watch           │
  │  ○ Backtest                     Screen 2: Chart                  │
  │  ○ Portfolio                    ...                               │
  │  ○ Trade History                                                  │
  │  ○ Logs              ─────────────────────────────               │
  │  ○ Settings                     Status Bar                        │
  └───────────────────────────────────────────────────────────────────┘

Threading:
  Start Bot → BotWorker QThread → cycle_complete signal → UI update
  Run Backtest → BacktestWorker QThread → result_ready → display
  Chart Load → DataFetchWorker QThread → data_ready → chart.update_chart()
  Market Watch → PricePollWorker QThread → prices_updated → table.update_prices()
"""

import time
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QStackedWidget, QPushButton, QLabel, QSizePolicy,
    QStatusBar, QApplication, QMessageBox
)
from PyQt5.QtCore import Qt, QTimer, pyqtSlot
from PyQt5.QtGui import QFont, QIcon

from ui.styles import MAIN_STYLESHEET
from ui.screens.dashboard import DashboardScreen
from ui.screens.market_watch import MarketWatchScreen
from ui.screens.chart_panel import ChartPanel
from ui.screens.strategy_control import StrategyControlScreen
from ui.screens.backtest_screen import BacktestScreen
from ui.screens.portfolio_screen import PortfolioScreen
from ui.screens.trade_history import TradeHistoryScreen
from ui.screens.log_viewer import LogViewerScreen
from ui.screens.settings_screen import SettingsScreen
from ui.workers import BotWorker, BacktestWorker, DataFetchWorker, PricePollWorker
from core.enums import BotMode
from utils.logger import get_logger

logger = get_logger(__name__)


class MainWindow(QMainWindow):
    """
    Application main window.
    
    Receives bot_service and data_manager as dependencies.
    Never creates these itself — injected from main.py.
    """

    def __init__(self, bot_service, data_manager, settings):
        super().__init__()
        self._bot_service = bot_service
        self._dm = data_manager
        self._settings = settings

        # Worker references (must keep alive or GC will kill the thread)
        self._bot_worker:   BotWorker       = None
        self._bt_worker:    BacktestWorker   = None
        self._chart_worker: DataFetchWorker  = None
        self._price_worker: PricePollWorker  = None

        self._setup_window()
        self._setup_ui()
        self._connect_signals()
        self._start_price_polling()

        logger.info("MainWindow initialized ✓")

    # ── Window Setup ──────────────────────────────────────────────────────────

    def _setup_window(self):
        self.setWindowTitle(f"{self._settings.app_name} {self._settings.version}")
        self.resize(1400, 900)
        self.setMinimumSize(1000, 700)
        self.setStyleSheet(MAIN_STYLESHEET)

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ── Sidebar ───────────────────────────────────────────────────────
        self.sidebar = self._build_sidebar()
        main_layout.addWidget(self.sidebar)

        # ── Content Stack ─────────────────────────────────────────────────
        self.stack = QStackedWidget()
        self.stack.setObjectName("content_area")
        main_layout.addWidget(self.stack, 1)

        # Create all screens
        self.dashboard_screen   = DashboardScreen()
        self.market_screen      = MarketWatchScreen()
        self.chart_screen       = ChartPanel()
        self.strategy_screen    = StrategyControlScreen()
        self.backtest_screen    = BacktestScreen()
        self.portfolio_screen   = PortfolioScreen()
        self.history_screen     = TradeHistoryScreen()
        self.log_screen         = LogViewerScreen()
        self.settings_screen    = SettingsScreen()

        for screen in [
            self.dashboard_screen, self.market_screen, self.chart_screen,
            self.strategy_screen, self.backtest_screen, self.portfolio_screen,
            self.history_screen, self.log_screen, self.settings_screen,
        ]:
            self.stack.addWidget(screen)

        # ── Status Bar ────────────────────────────────────────────────────
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_mode_label  = QLabel("Mode: IDLE")
        self.status_sym_label   = QLabel("Symbol: —")
        self.status_time_label  = QLabel("")
        self.status_bar.addPermanentWidget(self.status_mode_label)
        self.status_bar.addPermanentWidget(self.status_sym_label)
        self.status_bar.addPermanentWidget(self.status_time_label)

        # Clock ticker
        self._clock = QTimer(self)
        self._clock.timeout.connect(self._update_clock)
        self._clock.start(1000)

        # Navigate to Dashboard
        self._nav_buttons[0].setChecked(True)
        self.stack.setCurrentIndex(0)

    def _build_sidebar(self) -> QWidget:
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(200)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # App title
        title = QLabel("🤖 TradingBot Pro")
        title.setObjectName("sidebar_title")
        title.setWordWrap(True)
        layout.addWidget(title)

        layout.addSpacing(8)

        # Nav buttons
        nav_items = [
            ("📊  Dashboard",       0),
            ("📈  Market Watch",    1),
            ("📉  Chart",           2),
            ("⚙️   Strategy",       3),
            ("🔬  Backtest",        4),
            ("💼  Portfolio",       5),
            ("📋  Trade History",   6),
            ("📜  Logs",            7),
            ("🔧  Settings",        8),
        ]

        self._nav_buttons = []
        for label, idx in nav_items:
            btn = QPushButton(label)
            btn.setObjectName("nav_btn")
            btn.setCheckable(True)
            btn.setAutoExclusive(True)
            btn.clicked.connect(lambda checked, i=idx: self._navigate(i))
            layout.addWidget(btn)
            self._nav_buttons.append(btn)

        layout.addStretch()

        # Version label at bottom
        version_label = QLabel(f"v{self._settings.version}")
        version_label.setStyleSheet("color: #484f58; font-size: 10px; padding: 8px 20px;")
        layout.addWidget(version_label)

        return sidebar

    # ── Navigation ────────────────────────────────────────────────────────────

    def _navigate(self, index: int):
        self.stack.setCurrentIndex(index)
        # Trigger data refresh for specific screens
        if index == 5:  # Portfolio
            self._refresh_portfolio()
        elif index == 6:  # Trade History
            self._refresh_trade_history()

    # ── Signal Connections ────────────────────────────────────────────────────

    def _connect_signals(self):
        # Strategy control buttons
        self.strategy_screen.start_bot_requested.connect(self._on_start_bot)
        self.strategy_screen.stop_bot_requested.connect(self._on_stop_bot)

        # Market watch refresh
        self.market_screen.refresh_btn.clicked.connect(self._refresh_market_prices)

        # Chart load
        self.chart_screen.load_btn.clicked.connect(self._on_chart_load)

        # Backtest
        self.backtest_screen.run_backtest_requested.connect(self._on_run_backtest)

        # Trade history refresh
        self.history_screen.refresh_requested.connect(self._refresh_trade_history)

        # Settings saved
        self.settings_screen.settings_saved.connect(self._on_settings_changed)

    # ── Bot Control ───────────────────────────────────────────────────────────

    @pyqtSlot(str)
    def _on_start_bot(self, mode: str):
        """Start bot worker thread."""
        logger.info(f"Starting bot in {mode} mode...")

        bot_mode = BotMode.PAPER if mode == "paper" else BotMode.LIVE
        success = self._bot_service.start(bot_mode)

        if not success:
            QMessageBox.critical(self, "Start Failed", "Bot failed to start. Check logs.")
            self.strategy_screen.set_bot_running(False)
            return

        poll_interval = self._settings.polling_interval_seconds
        self._bot_worker = BotWorker(self._bot_service, interval_seconds=poll_interval)
        self._bot_worker.cycle_complete.connect(self._on_bot_cycle)
        self._bot_worker.signal_generated.connect(self._on_signal)
        self._bot_worker.error_occurred.connect(self._on_bot_error)
        self._bot_worker.start()

        self.dashboard_screen.update_bot_status(mode.upper(), "RUNNING")
        self.status_mode_label.setText(f"Mode: {mode.upper()}")
        self.strategy_screen.set_bot_running(True)
        logger.info("Bot worker started ✓")

    @pyqtSlot()
    def _on_stop_bot(self):
        """Stop bot worker thread cleanly."""
        if self._bot_worker:
            self._bot_worker.stop()
            self._bot_worker.wait(5000)   # Wait up to 5s for clean exit
            self._bot_worker = None

        self.dashboard_screen.update_bot_status("IDLE", "STOPPED")
        self.status_mode_label.setText("Mode: IDLE")
        self.strategy_screen.set_bot_running(False)
        logger.info("Bot stopped ✓")

    # ── Bot Cycle Update ──────────────────────────────────────────────────────

    @pyqtSlot(dict)
    def _on_bot_cycle(self, summary: dict):
        """Received from BotWorker on each cycle. Update relevant UI."""
        portfolio = summary.get("portfolio", {})
        prices    = summary.get("prices", {})
        mode      = summary.get("mode", "IDLE")
        signal    = summary.get("latest_signal")

        self.dashboard_screen.update_portfolio(portfolio)
        if signal:
            self.dashboard_screen.update_signal(signal)

        # Update market watch if it's visible
        if self.stack.currentIndex() == 1:
            self.market_screen.update_prices(prices)

        # Update portfolio if visible
        if self.stack.currentIndex() == 5:
            self._refresh_portfolio()

    @pyqtSlot(object)
    def _on_signal(self, signal):
        """New trade signal received."""
        self.dashboard_screen.update_signal(signal)
        if signal and signal.symbol:
            self.status_sym_label.setText(f"Signal: {signal.symbol} {signal.signal.value}")

    @pyqtSlot(str)
    def _on_bot_error(self, error: str):
        logger.error(f"Bot error: {error}")
        self.status_bar.showMessage(f"⚠ Error: {error}", 5000)

    # ── Backtest ──────────────────────────────────────────────────────────────

    @pyqtSlot(str, str, str, str)
    def _on_run_backtest(self, symbol: str, tf: str, start: str, end: str):
        logger.info(f"Starting backtest: {symbol} {tf} {start} → {end}")

        if self._bt_worker and self._bt_worker.isRunning():
            QMessageBox.warning(self, "Busy", "A backtest is already running.")
            return

        self._bt_worker = BacktestWorker(self._bot_service, symbol, tf, start, end)
        self._bt_worker.progress.connect(self.backtest_screen.update_progress)
        self._bt_worker.result_ready.connect(self._on_backtest_done)
        self._bt_worker.error_occurred.connect(self._on_backtest_error)
        self._bt_worker.start()

    @pyqtSlot(object)
    def _on_backtest_done(self, result):
        self.backtest_screen.display_result(result)
        if result and result.metrics:
            m = result.metrics
            self.status_bar.showMessage(
                f"Backtest done | Trades: {m.total_trades} | "
                f"WinRate: {m.win_rate:.1f}% | PnL: {m.total_pnl:+.2f}",
                10_000
            )

    @pyqtSlot(str)
    def _on_backtest_error(self, error: str):
        QMessageBox.critical(self, "Backtest Error", error)
        self.backtest_screen.run_btn.setEnabled(True)

    # ── Chart ─────────────────────────────────────────────────────────────────

    def _on_chart_load(self):
        symbol = self.chart_screen.symbol_combo.currentText()
        tf     = self.chart_screen.tf_combo.currentText()

        if self._chart_worker and self._chart_worker.isRunning():
            self._chart_worker.quit()
            self._chart_worker.wait(2000)

        # Try to get strategy for indicator computation
        strategy = getattr(self._bot_service, "_strategy", None)

        self._chart_worker = DataFetchWorker(self._dm, strategy, symbol, tf, limit=300)
        self._chart_worker.data_ready.connect(self._on_chart_data)
        self._chart_worker.error_occurred.connect(
            lambda e: self.status_bar.showMessage(f"Chart error: {e}", 3000)
        )
        self._chart_worker.start()
        self.status_bar.showMessage(f"Loading {symbol} {tf} chart...", 3000)

    @pyqtSlot(object, str)
    def _on_chart_data(self, df, symbol: str):
        self.chart_screen.update_chart(df, symbol)
        self.status_bar.showMessage(f"Chart loaded: {symbol} ({len(df)} bars)", 3000)

    # ── Market Watch Polling ──────────────────────────────────────────────────

    def _start_price_polling(self):
        symbols = self._dm.get_watchlist()
        self._price_worker = PricePollWorker(self._dm, symbols, interval=30)
        self._price_worker.prices_updated.connect(self._on_prices_update)
        self._price_worker.start()

    @pyqtSlot(dict)
    def _on_prices_update(self, prices: dict):
        self.market_screen.update_prices(prices)

    def _refresh_market_prices(self):
        # Trigger an immediate refresh
        if self._price_worker:
            pass  # The worker will poll on next interval
        logger.info("Market prices refresh requested")

    # ── Portfolio & Trade History ─────────────────────────────────────────────

    def _refresh_portfolio(self):
        positions = self._bot_service.get_open_positions()
        portfolio = self._bot_service.get_portfolio_summary()
        self.portfolio_screen.update_positions(positions, portfolio)

    def _refresh_trade_history(self):
        from database.trade_repo import get_recent_trades
        trades = get_recent_trades(limit=200)
        self.history_screen.load_trades(trades)
        count = len([t for t in trades if t.get("entry_time", 0) > 0])
        self.dashboard_screen.update_today_trades(count)

    # ── Settings ──────────────────────────────────────────────────────────────

    def _on_settings_changed(self):
        """Settings saved — update price polling watchlist."""
        if self._price_worker:
            new_symbols = self._dm.get_watchlist()
            self._price_worker.update_symbols(new_symbols)
        logger.info("Applied updated settings")

    # ── Clock ─────────────────────────────────────────────────────────────────

    def _update_clock(self):
        from datetime import datetime
        now = datetime.now().strftime("%H:%M:%S")
        self.status_time_label.setText(now)

    # ── Cleanup ───────────────────────────────────────────────────────────────

    def closeEvent(self, event):
        """Clean shutdown — stop all worker threads before closing."""
        logger.info("Application closing...")

        for worker in [self._bot_worker, self._bt_worker,
                       self._chart_worker, self._price_worker]:
            if worker and worker.isRunning():
                if hasattr(worker, "stop"):
                    worker.stop()
                worker.quit()
                worker.wait(3000)

        event.accept()
