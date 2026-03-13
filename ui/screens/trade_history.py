"""
ui/screens/trade_history.py
────────────────────────────
Closed trade history table with filtering.
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QTableWidget, QTableWidgetItem, QPushButton, QComboBox
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QColor

from utils.formatters import fmt_price, fmt_pnl, fmt_timestamp, price_decimals


class TradeHistoryScreen(QWidget):
    refresh_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        header = QLabel("📋 Trade History")
        header.setStyleSheet("font-size: 22px; font-weight: bold; color: #e6edf3;")
        layout.addWidget(header)

        # Controls
        ctrl = QHBoxLayout()
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["All", "Winners", "Losers"])
        self.filter_combo.currentIndexChanged.connect(self._apply_filter)
        ctrl.addWidget(QLabel("Filter:"))
        ctrl.addWidget(self.filter_combo)
        ctrl.addStretch()

        self.stats_label = QLabel("Total: 0 trades | Win: 0 | Loss: 0 | Net PnL: $0.00")
        self.stats_label.setStyleSheet("color: #8b949e; font-size: 12px;")
        ctrl.addWidget(self.stats_label)

        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.clicked.connect(self.refresh_requested)
        ctrl.addWidget(refresh_btn)
        layout.addLayout(ctrl)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(10)
        self.table.setHorizontalHeaderLabels([
            "Entry Time", "Exit Time", "Symbol", "Side", "Qty",
            "Entry Price", "Exit Price", "Fee", "PnL", "Strategy"
        ])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.setSortingEnabled(True)
        layout.addWidget(self.table)

        self._all_rows = []

    def load_trades(self, trades: list[dict]):
        """Load trade records from database into table."""
        self._all_rows = trades
        self._populate_table(trades)
        self._update_stats(trades)

    def _populate_table(self, trades: list[dict]):
        self.table.setRowCount(len(trades))
        for row, t in enumerate(trades):
            pnl = float(t.get("pnl") or 0.0)
            pnl_color  = "#3fb950" if pnl >= 0 else "#f85149"
            side_color = "#3fb950" if t.get("side") == "BUY" else "#f85149"
            entry_price = float(t.get("entry_price", 0))
            dec = price_decimals(entry_price)

            entry_ts = t.get("entry_time", 0)
            exit_ts  = t.get("exit_time", 0)
            entry_str = fmt_timestamp(entry_ts / 1000) if entry_ts and entry_ts > 1e10 else str(entry_ts)
            exit_str  = fmt_timestamp(exit_ts / 1000) if exit_ts and exit_ts > 1e10 else "—"

            cols = [
                (entry_str,                         "#8b949e"),
                (exit_str,                          "#8b949e"),
                (str(t.get("symbol", "")),           "#58a6ff"),
                (str(t.get("side", "")),             side_color),
                (f"{float(t.get('qty', 0)):.6f}",   "#e6edf3"),
                (fmt_price(entry_price, dec),        "#e6edf3"),
                (fmt_price(float(t.get("exit_price") or 0), dec), "#e6edf3"),
                (fmt_price(float(t.get("fee") or 0), 4), "#8b949e"),
                (fmt_pnl(pnl),                       pnl_color),
                (str(t.get("strategy_name", "")),    "#8b949e"),
            ]
            for col, (text, color) in enumerate(cols):
                item = QTableWidgetItem(text)
                item.setForeground(QColor(color))
                item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(row, col, item)

    def _apply_filter(self, idx: int):
        text = self.filter_combo.currentText()
        if text == "Winners":
            filtered = [t for t in self._all_rows if float(t.get("pnl") or 0) > 0]
        elif text == "Losers":
            filtered = [t for t in self._all_rows if float(t.get("pnl") or 0) <= 0]
        else:
            filtered = self._all_rows
        self._populate_table(filtered)

    def _update_stats(self, trades: list[dict]):
        total = len(trades)
        pnls  = [float(t.get("pnl") or 0) for t in trades]
        wins  = sum(1 for p in pnls if p > 0)
        losses= total - wins
        net   = sum(pnls)
        pnl_color = "#3fb950" if net >= 0 else "#f85149"
        self.stats_label.setText(
            f"Total: {total} | Wins: {wins} | Losses: {losses} | "
            f"Net PnL: <span style='color:{pnl_color};'>{fmt_pnl(net)}</span>"
        )
