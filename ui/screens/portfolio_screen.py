"""
ui/screens/portfolio_screen.py
───────────────────────────────
Open positions table with live PnL.
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QTableWidget, QTableWidgetItem
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from utils.formatters import fmt_price, fmt_pnl, fmt_pct, price_decimals


class PortfolioScreen(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        header = QLabel("💼 Portfolio — Open Positions")
        header.setStyleSheet("font-size: 22px; font-weight: bold; color: #e6edf3;")
        layout.addWidget(header)

        # Summary row
        summary = QHBoxLayout()
        self.total_val_label = QLabel("Total Value: —")
        self.unreal_label    = QLabel("Unrealized PnL: —")
        self.open_pos_label  = QLabel("Open Positions: 0")
        for lbl in [self.total_val_label, self.unreal_label, self.open_pos_label]:
            lbl.setStyleSheet("color: #8b949e; font-size: 13px; padding: 4px 12px;")
            summary.addWidget(lbl)
        summary.addStretch()
        layout.addLayout(summary)

        # Positions table
        self.table = QTableWidget()
        self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels([
            "Symbol", "Side", "Qty", "Avg Entry", "Current Price",
            "Stop Loss", "Take Profit", "Unreal. PnL", "Strategy"
        ])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table)

    def update_positions(self, positions: list, portfolio: dict = None):
        """
        Update position table.
        positions: list of Position objects or dict
        """
        self.table.setRowCount(len(positions))

        total_unreal = 0.0
        for row, pos in enumerate(positions):
            # Support both Position dataclass and dict (from DB)
            if hasattr(pos, "symbol"):
                symbol    = pos.symbol
                side      = pos.side.value if hasattr(pos.side, 'value') else str(pos.side)
                qty       = pos.qty
                avg_entry = pos.avg_entry
                curr_price= pos.current_price
                sl        = pos.stop_loss
                tp        = pos.take_profit
                unreal    = pos.unrealized_pnl
                strategy  = pos.strategy_name
            else:
                symbol    = pos.get("symbol", "")
                side      = pos.get("side", "")
                qty       = float(pos.get("qty", 0))
                avg_entry = float(pos.get("avg_entry", 0))
                curr_price= float(pos.get("current_price", 0))
                sl        = float(pos.get("stop_loss", 0))
                tp        = float(pos.get("take_profit", 0))
                unreal    = float(pos.get("unrealized_pnl", 0))
                strategy  = pos.get("strategy_name", "")

            total_unreal += unreal
            unreal_color = "#3fb950" if unreal >= 0 else "#f85149"
            side_color   = "#3fb950" if side == "BUY" else "#f85149"
            dec = price_decimals(avg_entry)

            cols = [
                (symbol,                        "#58a6ff"),
                (side,                          side_color),
                (f"{qty:.6f}",                  "#e6edf3"),
                (fmt_price(avg_entry, dec),      "#e6edf3"),
                (fmt_price(curr_price, dec),     "#e6edf3"),
                (fmt_price(sl, dec) if sl else "—", "#f85149"),
                (fmt_price(tp, dec) if tp else "—", "#3fb950"),
                (fmt_pnl(unreal),               unreal_color),
                (strategy,                      "#8b949e"),
            ]
            for col, (text, color) in enumerate(cols):
                item = QTableWidgetItem(text)
                item.setForeground(QColor(color))
                item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(row, col, item)

        # Update summary
        self.open_pos_label.setText(f"Open Positions: {len(positions)}")
        unreal_color = "#3fb950" if total_unreal >= 0 else "#f85149"
        self.unreal_label.setStyleSheet(f"color: {unreal_color}; font-size: 13px; padding: 4px 12px;")
        self.unreal_label.setText(f"Unrealized PnL: {fmt_pnl(total_unreal)}")

        if portfolio:
            self.total_val_label.setText(
                f"Total Value: {fmt_price(portfolio.get('total_value', 0), symbol='$')}"
            )
