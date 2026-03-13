"""
ui/screens/market_watch.py
───────────────────────────
Market Watch screen with a live price table for all watchlist symbols.
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QTableWidget, QTableWidgetItem, QPushButton, QLineEdit
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor

from utils.formatters import fmt_price, fmt_pct, price_decimals


class MarketWatchScreen(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self._price_prev: dict[str, float] = {}   # For change % calculation
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Header
        header = QLabel("📈 Market Watch")
        header.setStyleSheet("font-size: 22px; font-weight: bold; color: #e6edf3;")
        layout.addWidget(header)

        # Controls row
        ctrl = QHBoxLayout()
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Filter symbol...")
        self.search_box.setMaximumWidth(200)
        self.search_box.textChanged.connect(self._filter_table)
        ctrl.addWidget(QLabel("Search:"))
        ctrl.addWidget(self.search_box)
        ctrl.addStretch()
        self.refresh_btn = QPushButton("🔄 Refresh")
        self.refresh_btn.setObjectName("btn_primary")
        ctrl.addWidget(self.refresh_btn)
        layout.addLayout(ctrl)

        # Price table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "Symbol", "Price", "Change %", "Volume", "Signal", "Trend"
        ])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setColumnWidth(0, 120)
        self.table.setColumnWidth(1, 120)
        self.table.setColumnWidth(2, 100)
        self.table.setColumnWidth(3, 120)
        self.table.setColumnWidth(4, 80)
        layout.addWidget(self.table)

    def update_prices(self, prices: dict, signals: dict = None):
        """Update the table with new prices."""
        signals = signals or {}
        self.table.setRowCount(len(prices))

        for row, (symbol, price) in enumerate(prices.items()):
            prev = self._price_prev.get(symbol, price)
            change_pct = ((price - prev) / prev * 100) if prev > 0 else 0.0
            self._price_prev[symbol] = price

            signal = signals.get(symbol, "HOLD")
            trend = "▲ Bullish" if change_pct > 0 else ("▼ Bearish" if change_pct < 0 else "→ Neutral")

            items = [
                (symbol,                         "#e6edf3"),
                (fmt_price(price, price_decimals(price)), "#e6edf3"),
                (fmt_pct(change_pct),             "#3fb950" if change_pct >= 0 else "#f85149"),
                ("—",                             "#8b949e"),
                (signal,                          {"BUY": "#3fb950", "SELL": "#f85149"}.get(signal, "#8b949e")),
                (trend,                           "#3fb950" if "▲" in trend else "#f85149" if "▼" in trend else "#8b949e"),
            ]

            for col, (text, color) in enumerate(items):
                item = QTableWidgetItem(text)
                item.setForeground(QColor(color))
                item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(row, col, item)

    def _filter_table(self, text: str):
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item:
                match = text.upper() in item.text().upper()
                self.table.setRowHidden(row, not match)
