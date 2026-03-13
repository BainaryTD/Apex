"""
ui/screens/dashboard.py
────────────────────────
Main Dashboard screen showing bot status, portfolio summary,
recent signal, and mini market overview.
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QGridLayout, QGroupBox, QPlainTextEdit, QFrame
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont

from ui.widgets.stat_card import StatCard
from utils.formatters import fmt_price, fmt_pnl, fmt_pct, fmt_timestamp
import time


class DashboardScreen(QWidget):
    """
    Dashboard overview screen.
    Updated by MainWindow when BotWorker emits cycle_complete signal.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        # ── Header ────────────────────────────────────────────────────────
        header = QLabel("📊 Dashboard")
        header.setStyleSheet("font-size: 22px; font-weight: bold; color: #e6edf3; margin-bottom: 4px;")
        layout.addWidget(header)

        # ── Stat Cards Row ─────────────────────────────────────────────────
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(12)

        self.card_balance  = StatCard("Total Balance",   "$10,000.00")
        self.card_unreal   = StatCard("Unrealized PnL",  "$0.00",  change="+0.00%")
        self.card_realized = StatCard("Realized PnL",    "$0.00",  change="+0.00%")
        self.card_trades   = StatCard("Trades Today",    "0")

        for card in [self.card_balance, self.card_unreal, self.card_realized, self.card_trades]:
            cards_layout.addWidget(card)
        layout.addLayout(cards_layout)

        # ── Middle Row: Signal + Status + Market ───────────────────────────
        mid_layout = QHBoxLayout()
        mid_layout.setSpacing(12)

        # Latest Signal Panel
        signal_group = QGroupBox("Latest Signal")
        signal_layout = QVBoxLayout(signal_group)
        signal_layout.setSpacing(8)

        self.signal_symbol = QLabel("—")
        self.signal_symbol.setStyleSheet("font-size: 16px; font-weight: bold; color: #58a6ff;")

        self.signal_badge = QLabel("HOLD")
        self.signal_badge.setObjectName("badge_hold")
        self.signal_badge.setAlignment(Qt.AlignCenter)
        self.signal_badge.setFixedWidth(80)

        self.signal_price = QLabel("Price: —")
        self.signal_price.setStyleSheet("color: #8b949e;")

        self.signal_reason = QLabel("Waiting for signal...")
        self.signal_reason.setStyleSheet("color: #8b949e; font-size: 11px;")
        self.signal_reason.setWordWrap(True)

        signal_layout.addWidget(self.signal_symbol)
        signal_layout.addWidget(self.signal_badge)
        signal_layout.addWidget(self.signal_price)
        signal_layout.addWidget(self.signal_reason)
        signal_layout.addStretch()
        mid_layout.addWidget(signal_group, 1)

        # Bot Status Panel
        status_group = QGroupBox("Bot Status")
        status_layout = QVBoxLayout(status_group)

        self.status_label = QLabel("● STOPPED")
        self.status_label.setObjectName("status_stopped")
        self.status_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #f85149;")

        self.mode_label = QLabel("Mode: IDLE")
        self.mode_label.setStyleSheet("color: #8b949e;")

        self.uptime_label = QLabel("Uptime: —")
        self.uptime_label.setStyleSheet("color: #8b949e; font-size: 12px;")

        self.last_update_label = QLabel("Last update: —")
        self.last_update_label.setStyleSheet("color: #484f58; font-size: 11px;")

        status_layout.addWidget(self.status_label)
        status_layout.addWidget(self.mode_label)
        status_layout.addWidget(self.uptime_label)
        status_layout.addSpacing(8)
        status_layout.addWidget(self.last_update_label)
        status_layout.addStretch()
        mid_layout.addWidget(status_group, 1)

        # Open Positions Mini Table
        pos_group = QGroupBox("Positions Summary")
        pos_layout = QVBoxLayout(pos_group)

        self.positions_count_label = QLabel("Open positions: 0")
        self.positions_count_label.setStyleSheet("color: #8b949e;")

        self.unreal_pnl_label = QLabel("Total unrealized: $0.00")
        self.unreal_pnl_label.setStyleSheet("color: #8b949e;")

        self.drawdown_label = QLabel("Drawdown: 0.00%")
        self.drawdown_label.setStyleSheet("color: #8b949e;")

        pos_layout.addWidget(self.positions_count_label)
        pos_layout.addWidget(self.unreal_pnl_label)
        pos_layout.addWidget(self.drawdown_label)
        pos_layout.addStretch()
        mid_layout.addWidget(pos_group, 1)

        layout.addLayout(mid_layout)

        # ── Log Console Preview ────────────────────────────────────────────
        log_group = QGroupBox("Recent Activity Log")
        log_layout = QVBoxLayout(log_group)

        self.log_preview = QPlainTextEdit()
        self.log_preview.setObjectName("log_console")
        self.log_preview.setReadOnly(True)
        self.log_preview.setMaximumHeight(150)
        self.log_preview.setPlaceholderText("Log messages will appear here...")
        log_layout.addWidget(self.log_preview)

        layout.addWidget(log_group)
        layout.addStretch()

        # Start timer to update uptime
        self._start_time = None
        self._uptime_timer = QTimer(self)
        self._uptime_timer.timeout.connect(self._update_uptime)
        self._uptime_timer.start(1000)

    # ── Public Update Methods (called from MainWindow slots) ──────────────────

    def update_portfolio(self, summary: dict):
        """Update balance, PnL, positions from portfolio summary."""
        balance = summary.get("total_value", 0.0)
        initial = summary.get("initial_capital", 10_000.0)
        total_pnl = summary.get("total_pnl", 0.0)
        pnl_pct = summary.get("total_pnl_pct", 0.0)
        open_pos = summary.get("open_positions", 0)

        self.card_balance.update_value(fmt_price(balance, symbol="$"))

        pnl_color = "#3fb950" if total_pnl >= 0 else "#f85149"
        self.card_realized.update_value(fmt_pnl(total_pnl), color=pnl_color)

        self.positions_count_label.setText(f"Open positions: {open_pos}")

    def update_signal(self, signal):
        """Update latest signal display."""
        if not signal:
            return
        self.signal_symbol.setText(f"{signal.symbol}")
        self.signal_price.setText(f"Price: {fmt_price(signal.price, 4)}")
        self.signal_reason.setText(signal.reason)

        val = signal.signal.value
        badge_style = {
            "BUY":  ("BUY",  "#badge_buy",  "#238636", "#fff"),
            "SELL": ("SELL", "#badge_sell", "#b62324", "#fff"),
            "HOLD": ("HOLD", "#badge_hold", "#30363d", "#8b949e"),
        }.get(val, ("HOLD", "#badge_hold", "#30363d", "#8b949e"))

        self.signal_badge.setText(badge_style[0])
        self.signal_badge.setStyleSheet(
            f"background-color: {badge_style[2]}; color: {badge_style[3]}; "
            f"border-radius: 4px; padding: 4px 12px; font-weight: bold;"
        )

    def update_bot_status(self, mode: str, status: str):
        """Update bot status indicator."""
        is_running = status == "RUNNING"
        color = "#3fb950" if is_running else "#f85149"
        icon = "●" if is_running else "○"
        self.status_label.setText(f"{icon} {status}")
        self.status_label.setStyleSheet(f"font-size: 16px; font-weight: bold; color: {color};")
        self.mode_label.setText(f"Mode: {mode}")

        if is_running and not self._start_time:
            self._start_time = time.time()
        elif not is_running:
            self._start_time = None
            self.uptime_label.setText("Uptime: —")

        self.last_update_label.setText(f"Last update: {fmt_timestamp(time.time(), '%H:%M:%S')}")

    def append_log(self, level: str, message: str):
        """Append a log line to the preview console."""
        color = {"WARNING": "#d29922", "ERROR": "#f85149"}.get(level, "#8b949e")
        self.log_preview.appendPlainText(message)
        # Keep last 50 lines
        doc = self.log_preview.document()
        if doc.blockCount() > 50:
            cursor = self.log_preview.textCursor()
            cursor.movePosition(cursor.Start)
            cursor.select(cursor.BlockUnderCursor)
            cursor.removeSelectedText()
            cursor.deleteChar()

    def update_today_trades(self, count: int):
        self.card_trades.update_value(str(count))

    def _update_uptime(self):
        if self._start_time:
            elapsed = int(time.time() - self._start_time)
            h = elapsed // 3600
            m = (elapsed % 3600) // 60
            s = elapsed % 60
            self.uptime_label.setText(f"Uptime: {h:02d}h {m:02d}m {s:02d}s")
