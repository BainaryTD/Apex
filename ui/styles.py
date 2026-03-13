"""
ui/styles.py
─────────────
Professional dark theme QSS stylesheet for Trading Bot Pro.

Color palette:
  Background:  #0d1117 (near black)
  Surface:     #161b22 (dark card)
  Border:      #30363d (subtle border)
  Primary:     #58a6ff (bright blue)
  Success:     #3fb950 (green)
  Danger:      #f85149 (red)
  Warning:     #d29922 (amber)
  Text:        #e6edf3 (near white)
  Muted:       #8b949e (gray)
"""

MAIN_STYLESHEET = """
/* ── Global ──────────────────────────────────────────────── */
QMainWindow, QWidget {
    background-color: #0d1117;
    color: #e6edf3;
    font-family: "Segoe UI", "Inter", Arial, sans-serif;
    font-size: 13px;
}

QLabel {
    color: #e6edf3;
    background: transparent;
}

/* ── Sidebar / Navigation ────────────────────────────────── */
#sidebar {
    background-color: #010409;
    border-right: 1px solid #21262d;
    min-width: 200px;
    max-width: 200px;
}

#sidebar_title {
    color: #58a6ff;
    font-size: 15px;
    font-weight: bold;
    padding: 16px 16px 8px 16px;
    border-bottom: 1px solid #21262d;
}

QPushButton#nav_btn {
    background: transparent;
    color: #8b949e;
    border: none;
    text-align: left;
    padding: 10px 20px;
    font-size: 13px;
    border-radius: 0px;
}

QPushButton#nav_btn:hover {
    background-color: #161b22;
    color: #e6edf3;
}

QPushButton#nav_btn:checked {
    background-color: #1f2937;
    color: #58a6ff;
    border-left: 3px solid #58a6ff;
    font-weight: bold;
}

/* ── Content Area ────────────────────────────────────────── */
#content_area {
    background-color: #0d1117;
    padding: 0px;
}

/* ── Cards / Panels ──────────────────────────────────────── */
#card {
    background-color: #161b22;
    border: 1px solid #30363d;
    border-radius: 8px;
    padding: 16px;
}

#card_title {
    color: #8b949e;
    font-size: 11px;
    font-weight: bold;
    text-transform: uppercase;
    letter-spacing: 1px;
    margin-bottom: 4px;
}

#card_value {
    color: #e6edf3;
    font-size: 22px;
    font-weight: bold;
}

#card_value_green {
    color: #3fb950;
    font-size: 22px;
    font-weight: bold;
}

#card_value_red {
    color: #f85149;
    font-size: 22px;
    font-weight: bold;
}

/* ── Buttons ─────────────────────────────────────────────── */
QPushButton {
    background-color: #21262d;
    color: #c9d1d9;
    border: 1px solid #30363d;
    border-radius: 6px;
    padding: 8px 16px;
    font-size: 13px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #30363d;
    border-color: #8b949e;
}

QPushButton:pressed {
    background-color: #161b22;
}

QPushButton:disabled {
    color: #484f58;
    border-color: #21262d;
}

QPushButton#btn_start {
    background-color: #238636;
    color: #ffffff;
    border-color: #2ea043;
    font-weight: bold;
    padding: 10px 24px;
}

QPushButton#btn_start:hover {
    background-color: #2ea043;
}

QPushButton#btn_stop {
    background-color: #b62324;
    color: #ffffff;
    border-color: #f85149;
    font-weight: bold;
    padding: 10px 24px;
}

QPushButton#btn_stop:hover {
    background-color: #d1373d;
}

QPushButton#btn_primary {
    background-color: #1f6feb;
    color: #ffffff;
    border-color: #388bfd;
}

QPushButton#btn_primary:hover {
    background-color: #388bfd;
}

/* ── Tables ──────────────────────────────────────────────── */
QTableWidget, QTableView {
    background-color: #161b22;
    alternate-background-color: #1c2128;
    color: #e6edf3;
    border: 1px solid #30363d;
    border-radius: 6px;
    gridline-color: #21262d;
    selection-background-color: #1f2937;
    selection-color: #58a6ff;
}

QTableWidget::item, QTableView::item {
    padding: 8px 12px;
    border: none;
}

QHeaderView::section {
    background-color: #010409;
    color: #8b949e;
    border: none;
    border-bottom: 1px solid #30363d;
    padding: 8px 12px;
    font-weight: bold;
    font-size: 11px;
    text-transform: uppercase;
}

QHeaderView::section:hover {
    background-color: #161b22;
}

/* ── Input Fields ────────────────────────────────────────── */
QLineEdit, QSpinBox, QDoubleSpinBox, QDateEdit {
    background-color: #0d1117;
    color: #e6edf3;
    border: 1px solid #30363d;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 13px;
}

QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus {
    border-color: #388bfd;
    outline: none;
}

QLineEdit:disabled {
    color: #484f58;
    background-color: #161b22;
}

/* ── Dropdowns ───────────────────────────────────────────── */
QComboBox {
    background-color: #0d1117;
    color: #e6edf3;
    border: 1px solid #30363d;
    border-radius: 6px;
    padding: 8px 12px;
    min-width: 120px;
}

QComboBox:hover {
    border-color: #8b949e;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox QAbstractItemView {
    background-color: #161b22;
    color: #e6edf3;
    border: 1px solid #30363d;
    selection-background-color: #1f2937;
}

/* ── Progress Bar ────────────────────────────────────────── */
QProgressBar {
    background-color: #21262d;
    border: none;
    border-radius: 4px;
    height: 8px;
    text-align: center;
    color: transparent;
}

QProgressBar::chunk {
    background-color: #1f6feb;
    border-radius: 4px;
}

/* ── Scroll Bars ─────────────────────────────────────────── */
QScrollBar:vertical {
    background-color: #0d1117;
    width: 8px;
    border: none;
}

QScrollBar::handle:vertical {
    background-color: #30363d;
    border-radius: 4px;
    min-height: 20px;
}

QScrollBar::handle:vertical:hover {
    background-color: #8b949e;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    background-color: #0d1117;
    height: 8px;
    border: none;
}

QScrollBar::handle:horizontal {
    background-color: #30363d;
    border-radius: 4px;
    min-width: 20px;
}

/* ── Status Bar ──────────────────────────────────────────── */
QStatusBar {
    background-color: #010409;
    color: #8b949e;
    border-top: 1px solid #21262d;
    font-size: 12px;
}

/* ── Group Box ───────────────────────────────────────────── */
QGroupBox {
    background-color: #161b22;
    border: 1px solid #30363d;
    border-radius: 8px;
    margin-top: 1em;
    padding: 12px;
    color: #8b949e;
    font-weight: bold;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #58a6ff;
}

/* ── Log Viewer ──────────────────────────────────────────── */
QPlainTextEdit#log_console {
    background-color: #010409;
    color: #8b949e;
    border: 1px solid #21262d;
    border-radius: 4px;
    font-family: "Consolas", "Courier New", monospace;
    font-size: 12px;
    padding: 8px;
}

/* ── Tabs ────────────────────────────────────────────────── */
QTabWidget::pane {
    border: 1px solid #30363d;
    border-radius: 6px;
    background-color: #161b22;
}

QTabBar::tab {
    background-color: transparent;
    color: #8b949e;
    padding: 8px 16px;
    border-bottom: 2px solid transparent;
}

QTabBar::tab:selected {
    color: #58a6ff;
    border-bottom: 2px solid #58a6ff;
}

QTabBar::tab:hover {
    color: #c9d1d9;
}

/* ── Splitter ────────────────────────────────────────────── */
QSplitter::handle {
    background-color: #21262d;
}

/* ── Tooltips ────────────────────────────────────────────── */
QToolTip {
    background-color: #161b22;
    color: #e6edf3;
    border: 1px solid #30363d;
    border-radius: 4px;
    padding: 4px 8px;
}

/* ── Signal badges ───────────────────────────────────────── */
QLabel#badge_buy {
    background-color: #238636;
    color: #ffffff;
    border-radius: 4px;
    padding: 2px 10px;
    font-weight: bold;
    font-size: 11px;
}

QLabel#badge_sell {
    background-color: #b62324;
    color: #ffffff;
    border-radius: 4px;
    padding: 2px 10px;
    font-weight: bold;
    font-size: 11px;
}

QLabel#badge_hold {
    background-color: #30363d;
    color: #8b949e;
    border-radius: 4px;
    padding: 2px 10px;
    font-weight: bold;
    font-size: 11px;
}

/* ── Status indicators ───────────────────────────────────── */
QLabel#status_running {
    color: #3fb950;
    font-weight: bold;
}

QLabel#status_stopped {
    color: #f85149;
    font-weight: bold;
}

QLabel#status_idle {
    color: #8b949e;
    font-weight: bold;
}
"""


# ── Color constants for pyqtgraph and dynamic updates ─────────────────────────
COLORS = {
    "background": "#0d1117",
    "surface":    "#161b22",
    "border":     "#30363d",
    "primary":    "#58a6ff",
    "success":    "#3fb950",
    "danger":     "#f85149",
    "warning":    "#d29922",
    "text":       "#e6edf3",
    "muted":      "#8b949e",
    "candle_up":  "#3fb950",
    "candle_down":"#f85149",
    "ema_fast":   "#f0c040",
    "ema_slow":   "#58a6ff",
}
