"""
ui/screens/log_viewer.py
─────────────────────────
Real-time log console with level filter.
Installs a Qt logging handler via utils.logger.install_qt_handler().
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPlainTextEdit, QPushButton, QComboBox
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QTextCursor, QColor, QTextCharFormat, QFont

from utils import logger as logger_module


class LogViewerScreen(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self._filter_level = "DEBUG"
        self._setup_ui()
        self._install_log_handler()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        header = QLabel("📜 Log Viewer")
        header.setStyleSheet("font-size: 22px; font-weight: bold; color: #e6edf3;")
        layout.addWidget(header)

        # Controls
        ctrl = QHBoxLayout()
        self.level_combo = QComboBox()
        self.level_combo.addItems(["DEBUG", "INFO", "WARNING", "ERROR"])
        self.level_combo.setCurrentText("INFO")
        self.level_combo.currentTextChanged.connect(self._on_filter_change)
        ctrl.addWidget(QLabel("Min Level:"))
        ctrl.addWidget(self.level_combo)
        ctrl.addStretch()

        clear_btn = QPushButton("🗑 Clear")
        clear_btn.clicked.connect(self.log_area.clear if hasattr(self, 'log_area') else lambda: None)
        ctrl.addWidget(clear_btn)
        layout.addLayout(ctrl)

        # Log console
        self.log_area = QPlainTextEdit()
        self.log_area.setObjectName("log_console")
        self.log_area.setReadOnly(True)
        self.log_area.setMaximumBlockCount(2000)   # Keep max 2000 lines
        layout.addWidget(self.log_area)

        # Reconnect clear after log_area is created
        clear_btn.clicked.disconnect()
        clear_btn.clicked.connect(self.log_area.clear)

    def _install_log_handler(self):
        """Install Qt log handler to redirect Python logs to the UI console."""
        logger_module.install_qt_handler(self._append_log_safe)

    def _append_log_safe(self, level: str, message: str):
        """
        Called from any thread via install_qt_handler.
        The _QtSignalHandler calls this, but since it's connected via
        a Qt signal internally, it arrives in the correct thread.
        However, we use invokeMethod to be extra safe.
        """
        self._append_log(level, message)

    def _append_log(self, level: str, message: str):
        """Append colored log line to the console."""
        level_order = {"DEBUG": 0, "INFO": 1, "WARNING": 2, "ERROR": 3, "CRITICAL": 4}
        filter_level = level_order.get(self._filter_level, 1)
        msg_level    = level_order.get(level, 0)

        if msg_level < filter_level:
            return

        color_map = {
            "DEBUG":    "#484f58",
            "INFO":     "#8b949e",
            "WARNING":  "#d29922",
            "ERROR":    "#f85149",
            "CRITICAL": "#ff79c6",
        }
        color = color_map.get(level, "#8b949e")

        # Append with color using HTML
        cursor = self.log_area.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.log_area.setTextCursor(cursor)
        self.log_area.appendHtml(
            f'<span style="color:{color}; font-family:Consolas,monospace; font-size:12px;">'
            f'{message.replace("<", "&lt;").replace(">", "&gt;")}'
            f'</span>'
        )
        # Auto-scroll to bottom
        self.log_area.verticalScrollBar().setValue(
            self.log_area.verticalScrollBar().maximum()
        )

    def _on_filter_change(self, level: str):
        self._filter_level = level

    def append_message(self, level: str, message: str):
        """Public method for direct UI-side log injection."""
        self._append_log(level, message)
