"""
ui/screens/settings_screen.py
──────────────────────────────
Application settings form: API keys, mode, database path, etc.
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QFormLayout, QGroupBox,
    QLabel, QLineEdit, QPushButton, QComboBox,
    QSpinBox, QCheckBox, QHBoxLayout
)
from PyQt5.QtCore import pyqtSignal
from PyQt5.QtGui import QFont
from database.settings_repo import get_all_settings, bulk_set
from utils.logger import get_logger

logger = get_logger(__name__)


class SettingsScreen(QWidget):
    settings_saved = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._load()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        header = QLabel("🔧 Settings")
        header.setStyleSheet("font-size: 22px; font-weight: bold; color: #e6edf3;")
        layout.addWidget(header)

        # ── API Keys Group ────────────────────────────────────────────────
        api_group = QGroupBox("Exchange API Keys")
        api_form = QFormLayout(api_group)
        api_form.setSpacing(10)

        self.binance_key    = QLineEdit(); self.binance_key.setEchoMode(QLineEdit.Password)
        self.binance_secret = QLineEdit(); self.binance_secret.setEchoMode(QLineEdit.Password)
        self.binance_testnet = QCheckBox("Use Binance Testnet")
        self.binance_testnet.setChecked(True)

        api_form.addRow("Binance API Key:", self.binance_key)
        api_form.addRow("Binance Secret:",  self.binance_secret)
        api_form.addRow("",                 self.binance_testnet)
        layout.addWidget(api_group)

        # ── General Group ─────────────────────────────────────────────────
        gen_group = QGroupBox("General")
        gen_form = QFormLayout(gen_group)
        gen_form.setSpacing(10)

        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["paper", "live"])
        gen_form.addRow("Trading Mode:", self.mode_combo)

        self.db_path_edit = QLineEdit()
        self.db_path_edit.setPlaceholderText("./data/trading_bot.db")
        gen_form.addRow("Database Path:", self.db_path_edit)

        self.poll_spin = QSpinBox()
        self.poll_spin.setRange(5, 3600); self.poll_spin.setValue(60)
        self.poll_spin.setSuffix(" seconds")
        gen_form.addRow("Polling Interval:", self.poll_spin)

        self.watchlist_edit = QLineEdit()
        self.watchlist_edit.setPlaceholderText("BTCUSDT,ETHUSDT,XAUUSD,AAPL")
        gen_form.addRow("Watchlist Symbols:", self.watchlist_edit)

        layout.addWidget(gen_group)

        # ── Notification Group ────────────────────────────────────────────
        notif_group = QGroupBox("Notifications (Optional)")
        notif_form = QFormLayout(notif_group)
        notif_form.setSpacing(10)

        self.tg_token = QLineEdit(); self.tg_token.setEchoMode(QLineEdit.Password)
        self.tg_token.setPlaceholderText("Bot token from @BotFather")
        self.tg_chat_id = QLineEdit()
        self.tg_chat_id.setPlaceholderText("Your chat ID")

        notif_form.addRow("Telegram Bot Token:", self.tg_token)
        notif_form.addRow("Telegram Chat ID:",   self.tg_chat_id)
        layout.addWidget(notif_group)

        # ── Fee/Slippage ──────────────────────────────────────────────────
        fee_group = QGroupBox("Simulation Parameters")
        fee_form = QFormLayout(fee_group)
        fee_form.setSpacing(10)

        self.fee_rate_edit = QLineEdit("0.001")
        self.fee_rate_edit.setToolTip("Fee per trade (e.g. 0.001 = 0.1%)")
        self.slippage_edit = QLineEdit("0.0005")
        self.slippage_edit.setToolTip("Simulated slippage per trade")

        fee_form.addRow("Fee Rate:", self.fee_rate_edit)
        fee_form.addRow("Slippage %:", self.slippage_edit)
        layout.addWidget(fee_group)

        # Save button
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.save_btn = QPushButton("💾 Save Settings")
        self.save_btn.setObjectName("btn_primary")
        self.save_btn.clicked.connect(self._save)
        btn_row.addWidget(self.save_btn)
        layout.addLayout(btn_row)
        layout.addStretch()

    def _load(self):
        try:
            s = get_all_settings()
            self.binance_key.setText(s.get("binance_api_key", ""))
            self.binance_secret.setText(s.get("binance_api_secret", ""))
            self.binance_testnet.setChecked(s.get("binance_testnet", "true") == "true")
            self.mode_combo.setCurrentText(s.get("app_mode", "paper"))
            self.db_path_edit.setText(s.get("db_path", ""))
            self.poll_spin.setValue(int(s.get("polling_interval", 60)))
            self.watchlist_edit.setText(s.get("watchlist_symbols", "BTCUSDT,ETHUSDT,XAUUSD,AAPL"))
            self.tg_token.setText(s.get("telegram_bot_token", ""))
            self.tg_chat_id.setText(s.get("telegram_chat_id", ""))
            self.fee_rate_edit.setText(s.get("fee_rate", "0.001"))
            self.slippage_edit.setText(s.get("slippage_pct", "0.0005"))
        except Exception as e:
            logger.error(f"Settings load error: {e}")

    def _save(self):
        try:
            bulk_set({
                "binance_api_key":    self.binance_key.text(),
                "binance_api_secret": self.binance_secret.text(),
                "binance_testnet":    "true" if self.binance_testnet.isChecked() else "false",
                "app_mode":           self.mode_combo.currentText(),
                "db_path":            self.db_path_edit.text(),
                "polling_interval":   str(self.poll_spin.value()),
                "watchlist_symbols":  self.watchlist_edit.text(),
                "telegram_bot_token": self.tg_token.text(),
                "telegram_chat_id":   self.tg_chat_id.text(),
                "fee_rate":           self.fee_rate_edit.text(),
                "slippage_pct":       self.slippage_edit.text(),
            })
            self.save_btn.setText("✓ Saved!")
            self.settings_saved.emit()
            logger.info("Settings saved ✓")
            from PyQt5.QtCore import QTimer
            QTimer.singleShot(2000, lambda: self.save_btn.setText("💾 Save Settings"))
        except Exception as e:
            logger.error(f"Settings save error: {e}")
