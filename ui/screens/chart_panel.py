"""
ui/screens/chart_panel.py
──────────────────────────
Candlestick chart with EMA overlays and RSI panel using pyqtgraph.

Why pyqtgraph over matplotlib:
- Native Qt widget (no figure embedding overhead)
- Smooth real-time performance at 60fps
- Supports interactive zoom/pan
- Much better for live-updating data

Chart elements:
- OHLCV candlestick bars (green/red)
- EMA fast line (yellow)
- EMA slow line (blue)
- Volume bars (bottom)
- RSI panel (separate plotItem)
- Buy/sell markers on chart
"""

import numpy as np
import pyqtgraph as pg
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QComboBox, QPushButton, QSplitter
)
from PyQt5.QtCore import Qt
from ui.styles import COLORS


# ── Candlestick Item ──────────────────────────────────────────────────────────

class CandlestickItem(pg.GraphicsObject):
    """Custom pyqtgraph item to draw OHLCV candles."""

    def __init__(self, data):
        super().__init__()
        self._data = data  # list of (x, open, high, low, close)
        self._picture = None
        self._generate_picture()

    def _generate_picture(self):
        from PyQt5.QtGui import QPicture, QPainter, QPen, QColor, QBrush
        self._picture = QPicture()
        p = QPainter(self._picture)
        p.setRenderHint(QPainter.Antialiasing)

        if not self._data:
            p.end()
            return

        w = 0.4
        for x, o, h, l, c in self._data:
            is_bull = c >= o
            color = QColor(COLORS["candle_up"]) if is_bull else QColor(COLORS["candle_down"])
            pen = QPen(color)
            pen.setWidth(0)
            brush = QBrush(color)
            p.setPen(pen)
            # Wick
            p.drawLine(pg.Point(x, l), pg.Point(x, h))
            # Body
            p.fillRect(
                pg.QtCore.QRectF(x - w, min(o, c), w * 2, abs(c - o) + 1e-6),
                brush
            )
        p.end()

    def paint(self, p, *args):
        if self._picture:
            self._picture.play(p)

    def boundingRect(self):
        if not self._data:
            return pg.QtCore.QRectF()
        xs  = [d[0] for d in self._data]
        ys  = [d[2] for d in self._data] + [d[3] for d in self._data]
        return pg.QtCore.QRectF(min(xs) - 1, min(ys) * 0.999, max(xs) - min(xs) + 2, (max(ys) - min(ys)) * 1.001)

    def update_data(self, data):
        self._data = data
        self._generate_picture()
        self.update()
        self.informViewBoundsChanged()


# ── Chart Screen ──────────────────────────────────────────────────────────────

class ChartPanel(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self._df = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        # Header controls
        header = QLabel("📉 Chart")
        header.setStyleSheet("font-size: 22px; font-weight: bold; color: #e6edf3;")

        ctrl = QHBoxLayout()
        self.symbol_combo = QComboBox()
        self.symbol_combo.addItems(["BTCUSDT", "ETHUSDT", "XAUUSD", "AAPL"])
        self.tf_combo = QComboBox()
        self.tf_combo.addItems(["1m", "5m", "15m", "1h", "4h", "1d"])
        self.tf_combo.setCurrentText("1h")
        self.load_btn = QPushButton("Load Chart")
        self.load_btn.setObjectName("btn_primary")

        ctrl.addWidget(QLabel("Symbol:"))
        ctrl.addWidget(self.symbol_combo)
        ctrl.addWidget(QLabel("Timeframe:"))
        ctrl.addWidget(self.tf_combo)
        ctrl.addWidget(self.load_btn)
        ctrl.addStretch()

        layout.addWidget(header)
        layout.addLayout(ctrl)

        # ── pyqtgraph Plot Layout ────────────────────────────────────────
        pg.setConfigOption("background", COLORS["background"])
        pg.setConfigOption("foreground", COLORS["muted"])

        self.plot_widget = pg.GraphicsLayoutWidget()
        self.plot_widget.setMinimumHeight(400)

        # Price plot (main)
        self.price_plot = self.plot_widget.addPlot(row=0, col=0)
        self.price_plot.setLabel("left", "Price", color=COLORS["muted"])
        self.price_plot.showGrid(x=True, y=True, alpha=0.2)
        self.price_plot.setAxisItems({"bottom": pg.DateAxisItem()})

        # EMA lines
        self.ema_fast_line = self.price_plot.plot(
            pen=pg.mkPen(COLORS["ema_fast"], width=1.5), name="EMA Fast"
        )
        self.ema_slow_line = self.price_plot.plot(
            pen=pg.mkPen(COLORS["ema_slow"], width=1.5), name="EMA Slow"
        )

        # Candlestick item (placeholder)
        self.candle_item = CandlestickItem([])
        self.price_plot.addItem(self.candle_item)

        # Buy/sell scatter markers
        self.buy_markers = pg.ScatterPlotItem(size=12, symbol="t", brush=pg.mkBrush(COLORS["success"]))
        self.sell_markers = pg.ScatterPlotItem(size=12, symbol="t1", brush=pg.mkBrush(COLORS["danger"]))
        self.price_plot.addItem(self.buy_markers)
        self.price_plot.addItem(self.sell_markers)

        # RSI plot (bottom)
        self.plot_widget.nextRow()
        self.rsi_plot = self.plot_widget.addPlot(row=1, col=0)
        self.rsi_plot.setLabel("left", "RSI", color=COLORS["muted"])
        self.rsi_plot.setMaximumHeight(120)
        self.rsi_plot.setAxisItems({"bottom": pg.DateAxisItem()})
        self.rsi_plot.showGrid(x=True, y=True, alpha=0.2)
        self.rsi_plot.setYRange(0, 100)
        self.rsi_line = self.rsi_plot.plot(pen=pg.mkPen("#da8ef5", width=1.5))
        # Overbought/oversold reference lines
        self.rsi_plot.addLine(y=70, pen=pg.mkPen("#f85149", style=Qt.DashLine, width=0.8))
        self.rsi_plot.addLine(y=30, pen=pg.mkPen("#3fb950", style=Qt.DashLine, width=0.8))

        # Link x-axes
        self.rsi_plot.setXLink(self.price_plot)

        layout.addWidget(self.plot_widget)

        # Info label
        self.info_label = QLabel("Load a symbol to display chart")
        self.info_label.setStyleSheet("color: #8b949e; font-size: 12px;")
        layout.addWidget(self.info_label)

    def update_chart(self, df, symbol: str = ""):
        """
        Render chart with OHLCV data + indicator columns.
        Called from MainWindow after DataFetchWorker emits data_ready.
        
        df must have columns: timestamp(ms), open, high, low, close, volume
        Optionally: ema_fast, ema_slow, rsi
        """
        if df is None or df.empty:
            return

        self._df = df

        # Convert ms timestamps to seconds for pyqtgraph DateAxisItem
        ts = df["timestamp"].values / 1000.0
        opens  = df["open"].values
        highs  = df["high"].values
        lows   = df["low"].values
        closes = df["close"].values

        # Candlestick data
        candle_data = [
            (float(ts[i]), float(opens[i]), float(highs[i]), float(lows[i]), float(closes[i]))
            for i in range(len(df))
        ]
        self.candle_item.update_data(candle_data)

        # EMA lines
        if "ema_fast" in df.columns:
            valid_fast = df["ema_fast"].dropna()
            ts_fast = ts[valid_fast.index]
            self.ema_fast_line.setData(x=ts_fast, y=valid_fast.values)

        if "ema_slow" in df.columns:
            valid_slow = df["ema_slow"].dropna()
            ts_slow = ts[valid_slow.index]
            self.ema_slow_line.setData(x=ts_slow, y=valid_slow.values)

        # RSI
        if "rsi" in df.columns:
            valid_rsi = df["rsi"].dropna()
            ts_rsi = ts[valid_rsi.index]
            self.rsi_line.setData(x=ts_rsi, y=valid_rsi.values)

        # Auto-range
        self.price_plot.autoRange()

        last_price = float(df.iloc[-1]["close"])
        last_rsi = df["rsi"].iloc[-1] if "rsi" in df.columns else None
        rsi_str = f" | RSI: {last_rsi:.1f}" if last_rsi else ""
        self.info_label.setText(
            f"{symbol} — {len(df)} bars | Last: {last_price:.4f}{rsi_str}"
        )

    def add_trade_markers(self, trades: list):
        """Add buy/sell triangles on chart for backtest or live trades."""
        if not self._df is None:
            return
        # TODO: map trade timestamps to chart x positions
        pass
