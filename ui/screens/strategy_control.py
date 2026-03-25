"""
ui/screens/strategy_control.py
────────────────────────────────
Strategy configuration and bot control screen.
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QGroupBox, QFormLayout, QComboBox, QDoubleSpinBox,
    QSpinBox, QLineEdit, QPushButton, QCheckBox
)
from PyQt5.QtCore import Qt, pyqtSignal
from database.settings_repo import get_all_settings, bulk_set
from utils.logger import get_logger

logger = get_logger(__name__)


class StrategyControlScreen(QWidget):
    start_bot_requested = pyqtSignal(str)  # mode string
    stop_bot_requested  = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._bot_running = False
        self._setup_ui()
        self._load_settings()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        header = QLabel("⚙️ Strategy Control")
        header.setStyleSheet("font-size: 22px; font-weight: bold; color: #e6edf3;")
        layout.addWidget(header)

        # ── Main Content Row ──────────────────────────────────────────────
        row = QHBoxLayout()
        row.setSpacing(16)

        # ── Strategy Config Group ─────────────────────────────────────────
        strategy_group = QGroupBox("Strategy Settings (ตั้งค่ากลยุทธ์)")
        sf = QFormLayout(strategy_group)
        sf.setSpacing(10)

        self.strategy_combo = QComboBox()
        self.strategy_combo.addItems(["EMA_RSI"])
        self.strategy_combo.setToolTip("เลือกกลยุทธ์ที่ต้องการใช้เทรด")
        sf.addRow("Strategy (กลยุทธ์):", self.strategy_combo)

        self.symbol_edit = QLineEdit("BTCUSDT")
        self.symbol_edit.setToolTip("ชื่อเหรียญหรือหุ้นที่ต้องการเทรด (เช่น BTCUSDT, AAPL)")
        sf.addRow("Symbol (เหรียญ/หุ้น):", self.symbol_edit)

        self.tf_combo = QComboBox()
        self.tf_combo.addItems(["1m", "5m", "15m", "30m", "1h", "4h", "1d"])
        self.tf_combo.setCurrentText("1h")
        self.tf_combo.setToolTip("กรอบเวลาแท่งเทียนที่ใช้คำนวณสัญญาณเทรด")
        sf.addRow("Timeframe (กรอบเวลา):", self.tf_combo)

        self.ema_fast_spin = QSpinBox()
        self.ema_fast_spin.setRange(2, 200); self.ema_fast_spin.setValue(9)
        self.ema_fast_spin.setToolTip("จำนวนแท่งเทียนสำหรับคำนวณเส้นค่าเฉลี่ยเคลื่อนที่แบบเร็ว")
        sf.addRow("EMA Fast Period (เส้น EMA เร็ว):", self.ema_fast_spin)

        self.ema_slow_spin = QSpinBox()
        self.ema_slow_spin.setRange(2, 500); self.ema_slow_spin.setValue(21)
        self.ema_slow_spin.setToolTip("จำนวนแท่งเทียนสำหรับคำนวณเส้นค่าเฉลี่ยเคลื่อนที่แบบช้า")
        sf.addRow("EMA Slow Period (เส้น EMA ช้า):", self.ema_slow_spin)

        self.rsi_period_spin = QSpinBox()
        self.rsi_period_spin.setRange(2, 100); self.rsi_period_spin.setValue(14)
        self.rsi_period_spin.setToolTip("จำนวนแท่งเทียนสำหรับนำมาใช้คำนวณดัชนีแรงแกว่ง (RSI)")
        sf.addRow("RSI Period (รอบคำนวณ RSI):", self.rsi_period_spin)

        self.rsi_ob_spin = QDoubleSpinBox()
        self.rsi_ob_spin.setRange(50, 99); self.rsi_ob_spin.setValue(70)
        self.rsi_ob_spin.setToolTip("ระดับค่า RSI ที่เข้าเขตที่มีการซื้อมากเกินไป (Overbought มักเป็นสัญญาณขาย)")
        sf.addRow("RSI Overbought (จุดซื้อมากเกินไป):", self.rsi_ob_spin)

        self.rsi_os_spin = QDoubleSpinBox()
        self.rsi_os_spin.setRange(1, 49); self.rsi_os_spin.setValue(30)
        self.rsi_os_spin.setToolTip("ระดับค่า RSI ที่เข้าเขตที่มีการขายมากเกินไป (Oversold มักเป็นสัญญาณซื้อ)")
        sf.addRow("RSI Oversold (จุดขายมากเกินไป):", self.rsi_os_spin)

        row.addWidget(strategy_group, 1)

        # ── Risk Config Group ─────────────────────────────────────────────
        risk_group = QGroupBox("Risk Management (การจัดการความเสี่ยง)")
        rf = QFormLayout(risk_group)
        rf.setSpacing(10)

        self.capital_spin = QDoubleSpinBox()
        self.capital_spin.setRange(100, 10_000_000); self.capital_spin.setValue(10_000)
        self.capital_spin.setPrefix("$"); self.capital_spin.setDecimals(2)
        self.capital_spin.setToolTip("รวมจำนวนเงินทุนเริ่มต้น (จำลอง) ในพอร์ตการเทรด")
        rf.addRow("Initial Capital (ทุนเริ่มต้น):", self.capital_spin)

        self.risk_spin = QDoubleSpinBox()
        self.risk_spin.setRange(0.1, 10); self.risk_spin.setValue(1.0)
        self.risk_spin.setSuffix("%"); self.risk_spin.setDecimals(2)
        self.risk_spin.setToolTip("ความเสี่ยง (%) ของเงินทุนทั้งหมดที่ยอมจ่าย/สูญเสียได้ต่อไม้")
        rf.addRow("Risk per Trade (ความเสี่ยงต่อไม้):", self.risk_spin)

        self.sl_spin = QDoubleSpinBox()
        self.sl_spin.setRange(0.1, 50); self.sl_spin.setValue(2.0)
        self.sl_spin.setSuffix("%"); self.sl_spin.setDecimals(2)
        self.sl_spin.setToolTip("กี่เปอร์เซ็นต์ส่วนต่างจากราคาเข้า ก่อนถึงจุดตัดขาดทุนอัตโนมัติ")
        rf.addRow("Stop Loss % (จุดตัดขาดทุน):", self.sl_spin)

        self.tp_spin = QDoubleSpinBox()
        self.tp_spin.setRange(0.1, 100); self.tp_spin.setValue(4.0)
        self.tp_spin.setSuffix("%"); self.tp_spin.setDecimals(2)
        self.tp_spin.setToolTip("กี่เปอร์เซ็นต์ส่วนต่างกำไรจากราคาเข้า ถึงจุดเปิดบิลทำกำไรปิดออเดอร์")
        rf.addRow("Take Profit % (จุดทำกำไร):", self.tp_spin)

        self.max_pos_spin = QSpinBox()
        self.max_pos_spin.setRange(1, 50); self.max_pos_spin.setValue(5)
        self.max_pos_spin.setToolTip("ล็อกวงเงินจำกัดว่าเปิดออเดอร์ได้พร้อมกันกี่ไม้สูงสุด")
        rf.addRow("Max Open Positions (ออเดอร์เปิดสูงสุด):", self.max_pos_spin)

        self.daily_loss_spin = QDoubleSpinBox()
        self.daily_loss_spin.setRange(1, 99); self.daily_loss_spin.setValue(5.0)
        self.daily_loss_spin.setSuffix("%")
        self.daily_loss_spin.setToolTip("เปอร์เซ็นต์ขาดทุนสะสมรวมรายวันที่ระบบแตะลงขีดแล้วจะหยุดบอททำงาน")
        rf.addRow("Max Daily Loss (ขาดทุนรายวันสูงสุด):", self.daily_loss_spin)

        self.max_dd_spin = QDoubleSpinBox()
        self.max_dd_spin.setRange(1, 99); self.max_dd_spin.setValue(15.0)
        self.max_dd_spin.setSuffix("%")
        self.max_dd_spin.setToolTip("เปอร์เซ็นต์พอร์ตรวมลดลงตัวทอปสูงสุดที่ยอมรับได้ ก่อนบังคับให้บอทตัวนี้สลับโหมดหยุด")
        rf.addRow("Max Drawdown (ขาดทุนรวมพอร์ตสูงสุด):", self.max_dd_spin)

        row.addWidget(risk_group, 1)
        layout.addLayout(row)

        # ── Action Buttons ────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        self.save_btn = QPushButton("💾 Save Config")
        self.save_btn.setObjectName("btn_primary")
        self.save_btn.clicked.connect(self._save_settings)

        self.start_btn = QPushButton("▶ Start Bot (Paper)")
        self.start_btn.setObjectName("btn_start")
        self.start_btn.clicked.connect(self._on_start)

        self.stop_btn = QPushButton("■ Stop Bot")
        self.stop_btn.setObjectName("btn_stop")
        self.stop_btn.clicked.connect(self._on_stop)
        self.stop_btn.setEnabled(False)

        btn_row.addWidget(self.save_btn)
        btn_row.addStretch()
        btn_row.addWidget(self.start_btn)
        btn_row.addWidget(self.stop_btn)
        layout.addLayout(btn_row)
        layout.addStretch()

    def _load_settings(self):
        """Populate form fields from database."""
        try:
            s = get_all_settings()
            self.symbol_edit.setText(s.get("default_symbol", "BTCUSDT"))
            self.tf_combo.setCurrentText(s.get("default_timeframe", "1h"))
            self.ema_fast_spin.setValue(int(s.get("ema_fast", 9)))
            self.ema_slow_spin.setValue(int(s.get("ema_slow", 21)))
            self.rsi_period_spin.setValue(int(s.get("rsi_period", 14)))
            self.rsi_ob_spin.setValue(float(s.get("rsi_overbought", 70)))
            self.rsi_os_spin.setValue(float(s.get("rsi_oversold", 30)))
            self.capital_spin.setValue(float(s.get("initial_capital", 10000)))
            self.risk_spin.setValue(float(s.get("risk_per_trade", 1.0)))
            self.sl_spin.setValue(float(s.get("stop_loss_pct", 2.0)))
            self.tp_spin.setValue(float(s.get("take_profit_pct", 4.0)))
            self.max_pos_spin.setValue(int(s.get("max_open_positions", 5)))
            self.daily_loss_spin.setValue(float(s.get("max_daily_loss_pct", 5.0)))
            self.max_dd_spin.setValue(float(s.get("max_drawdown_pct", 15.0)))
        except Exception as e:
            logger.error(f"Error loading settings: {e}")

    def _save_settings(self):
        """Save current form values to database."""
        try:
            bulk_set({
                "default_symbol":     self.symbol_edit.text().strip().upper(),
                "default_timeframe":  self.tf_combo.currentText(),
                "ema_fast":           str(self.ema_fast_spin.value()),
                "ema_slow":           str(self.ema_slow_spin.value()),
                "rsi_period":         str(self.rsi_period_spin.value()),
                "rsi_overbought":     str(self.rsi_ob_spin.value()),
                "rsi_oversold":       str(self.rsi_os_spin.value()),
                "initial_capital":    str(self.capital_spin.value()),
                "risk_per_trade":     str(self.risk_spin.value()),
                "stop_loss_pct":      str(self.sl_spin.value()),
                "take_profit_pct":    str(self.tp_spin.value()),
                "max_open_positions": str(self.max_pos_spin.value()),
                "max_daily_loss_pct": str(self.daily_loss_spin.value()),
                "max_drawdown_pct":   str(self.max_dd_spin.value()),
                "strategy_name":      self.strategy_combo.currentText(),
            })
            logger.info("Settings saved ✓")
            self.save_btn.setText("✓ Saved!")
            QTimer = __import__("PyQt5.QtCore", fromlist=["QTimer"]).QTimer
            QTimer.singleShot(2000, lambda: self.save_btn.setText("💾 Save Config"))
        except Exception as e:
            logger.error(f"Save settings error: {e}")

    def _on_start(self):
        self._save_settings()
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self._bot_running = True
        self.start_bot_requested.emit("paper")

    def _on_stop(self):
        self.stop_bot_requested.emit()
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self._bot_running = False

    def set_bot_running(self, running: bool):
        self._bot_running = running
        self.start_btn.setEnabled(not running)
        self.stop_btn.setEnabled(running)
