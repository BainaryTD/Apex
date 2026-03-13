"""
ui/screens/backtest_screen.py
──────────────────────────────
Backtest UI: parameter selection, progress bar, results table, equity curve.
"""

import pyqtgraph as pg
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QGroupBox,
    QFormLayout, QComboBox, QDateEdit, QPushButton, QProgressBar,
    QTableWidget, QTableWidgetItem, QSplitter, QFrame
)
from PyQt5.QtCore import Qt, QDate, pyqtSignal
from PyQt5.QtGui import QColor

from ui.styles import COLORS
from utils.formatters import fmt_price, fmt_pct, fmt_pnl, fmt_timestamp


class BacktestScreen(QWidget):
    run_backtest_requested = pyqtSignal(str, str, str, str)  # symbol, tf, start, end

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        header = QLabel("🔬 Backtest")
        header.setStyleSheet("font-size: 22px; font-weight: bold; color: #e6edf3;")
        layout.addWidget(header)

        # ── Config Row ────────────────────────────────────────────────────
        config_group = QGroupBox("Backtest Parameters")
        cf = QHBoxLayout(config_group)
        cf.setSpacing(16)

        form1 = QFormLayout()
        self.symbol_combo = QComboBox()
        self.symbol_combo.addItems(["BTCUSDT", "ETHUSDT", "XAUUSD", "AAPL", "MSFT"])
        self.symbol_combo.setEditable(True)
        form1.addRow("Symbol:", self.symbol_combo)

        self.tf_combo = QComboBox()
        self.tf_combo.addItems(["1h", "4h", "1d", "15m"])
        form1.addRow("Timeframe:", self.tf_combo)

        form2 = QFormLayout()
        self.start_date = QDateEdit(QDate.currentDate().addYears(-1))
        self.start_date.setCalendarPopup(True)
        self.start_date.setDisplayFormat("yyyy-MM-dd")
        form2.addRow("Start Date:", self.start_date)

        self.end_date = QDateEdit(QDate.currentDate())
        self.end_date.setCalendarPopup(True)
        self.end_date.setDisplayFormat("yyyy-MM-dd")
        form2.addRow("End Date:", self.end_date)

        self.run_btn = QPushButton("▶ Run Backtest")
        self.run_btn.setObjectName("btn_start")
        self.run_btn.clicked.connect(self._on_run)

        cf.addLayout(form1)
        cf.addLayout(form2)
        cf.addStretch()
        cf.addWidget(self.run_btn, alignment=Qt.AlignBottom)
        layout.addWidget(config_group)

        # ── Progress ──────────────────────────────────────────────────────
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        # ── Splitter: results + chart ─────────────────────────────────────
        splitter = QSplitter(Qt.Vertical)

        # Metrics panel
        metrics_group = QGroupBox("Performance Metrics")
        metrics_layout = QHBoxLayout(metrics_group)
        self.metric_labels = {}
        metrics = [
            ("Total Trades", "total_trades"),
            ("Win Rate",     "win_rate"),
            ("Total PnL",    "total_pnl"),
            ("Max Drawdown", "max_drawdown_pct"),
            ("Sharpe Ratio", "sharpe_ratio"),
            ("Profit Factor","profit_factor"),
            ("Best Trade",   "best_trade"),
            ("Worst Trade",  "worst_trade"),
        ]
        for title, key in metrics:
            col = QVBoxLayout()
            title_lbl = QLabel(title.upper())
            title_lbl.setStyleSheet("color: #8b949e; font-size: 10px; font-weight: bold;")
            val_lbl = QLabel("—")
            val_lbl.setStyleSheet("font-size: 17px; font-weight: bold; color: #e6edf3;")
            col.addWidget(title_lbl)
            col.addWidget(val_lbl)
            metrics_layout.addLayout(col)
            self.metric_labels[key] = val_lbl
        splitter.addWidget(metrics_group)

        # Equity curve chart
        pg.setConfigOption("background", COLORS["background"])
        pg.setConfigOption("foreground", COLORS["muted"])
        self.equity_plot = pg.PlotWidget()
        self.equity_plot.setLabel("left", "Portfolio Value ($)")
        self.equity_plot.setLabel("bottom", "Bar")
        self.equity_plot.showGrid(x=True, y=True, alpha=0.2)
        self.equity_curve_line = self.equity_plot.plot(pen=pg.mkPen(COLORS["primary"], width=2))
        splitter.addWidget(self.equity_plot)

        # Trade history table
        self.trade_table = QTableWidget()
        self.trade_table.setColumnCount(9)
        self.trade_table.setHorizontalHeaderLabels([
            "#", "Side", "Entry Price", "Exit Price", "Qty", "Fee", "PnL", "Exit Reason", "Entry Time"
        ])
        self.trade_table.horizontalHeader().setStretchLastSection(True)
        self.trade_table.setAlternatingRowColors(True)
        self.trade_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.trade_table.verticalHeader().setVisible(False)
        splitter.addWidget(self.trade_table)

        splitter.setSizes([100, 300, 250])
        layout.addWidget(splitter)

    def _on_run(self):
        symbol = self.symbol_combo.currentText().strip().upper()
        tf     = self.tf_combo.currentText()
        start  = self.start_date.date().toString("yyyy-MM-dd")
        end    = self.end_date.date().toString("yyyy-MM-dd")

        self.run_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.run_backtest_requested.emit(symbol, tf, start, end)

    def update_progress(self, pct: int):
        self.progress_bar.setValue(pct)

    def display_result(self, result):
        """Show backtest result. Called from MainWindow slot (main thread)."""
        self.run_btn.setEnabled(True)
        self.progress_bar.setVisible(False)

        if not result or not result.success:
            self.metric_labels["total_trades"].setText(f"Error: {getattr(result, 'error', '?')}")
            return

        m = result.metrics

        # Metrics
        def _set(key, value, color="#e6edf3"):
            self.metric_labels[key].setText(value)
            self.metric_labels[key].setStyleSheet(f"font-size: 17px; font-weight: bold; color: {color};")

        _set("total_trades",    str(m.total_trades))
        _set("win_rate",        f"{m.win_rate:.1f}%",       "#3fb950" if m.win_rate >= 50 else "#f85149")
        _set("total_pnl",       fmt_pnl(m.total_pnl),       "#3fb950" if m.total_pnl >= 0 else "#f85149")
        _set("max_drawdown_pct",f"{m.max_drawdown_pct:.1f}%","#f85149")
        _set("sharpe_ratio",    f"{m.sharpe_ratio:.2f}",    "#3fb950" if m.sharpe_ratio > 1 else "#d29922")
        _set("profit_factor",   f"{m.profit_factor:.2f}",   "#3fb950" if m.profit_factor > 1 else "#f85149")
        _set("best_trade",      fmt_pnl(m.best_trade),      "#3fb950")
        _set("worst_trade",     fmt_pnl(m.worst_trade),     "#f85149")

        # Equity curve
        self.equity_curve_line.setData(result.equity_curve)

        # Trade table
        trades = result.trades
        self.trade_table.setRowCount(len(trades))
        for row, t in enumerate(trades):
            is_win = t.pnl > 0
            pnl_color = "#3fb950" if is_win else "#f85149"
            side_color = "#3fb950" if t.side == "BUY" else "#f85149"

            data = [
                (str(row + 1),             "#8b949e"),
                (t.side,                   side_color),
                (fmt_price(t.entry_price, 4), "#e6edf3"),
                (fmt_price(t.exit_price, 4),  "#e6edf3"),
                (f"{t.qty:.4f}",           "#e6edf3"),
                (fmt_price(t.fee, 4),      "#8b949e"),
                (fmt_pnl(t.pnl),           pnl_color),
                (t.exit_reason,            "#8b949e"),
                (fmt_timestamp(t.entry_time / 1000) if t.entry_time > 1e10 else str(t.entry_bar), "#8b949e"),
            ]
            for col, (text, color) in enumerate(data):
                item = QTableWidgetItem(text)
                item.setForeground(QColor(color))
                item.setTextAlignment(Qt.AlignCenter)
                self.trade_table.setItem(row, col, item)
