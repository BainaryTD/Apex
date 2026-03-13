"""
main.py
────────
Trading Bot Pro — Application Entry Point

Boot sequence:
1. Load settings from .env
2. Setup logging
3. Initialize database (create tables if needed)
4. Create DataManager
5. Create BotService
6. Start PyQt5 application
7. Show MainWindow
8. Clean shutdown on exit

Run with:
    python main.py

Requirements:
    pip install -r requirements.txt
"""

import sys
import os

# ── Ensure project root is on path ────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ── Load settings FIRST (before any module imports that read settings) ─────────
from config.settings import settings

# ── Setup logging SECOND ──────────────────────────────────────────────────────
from utils.logger import get_logger
logger = get_logger("main")
logger.info(f"Starting {settings.app_name} {settings.version}")
logger.info(f"Mode: {settings.app_mode.upper()} | Python: {sys.version.split()[0]}")

# ── Initialize Database ───────────────────────────────────────────────────────
from database.connection import initialize_database
initialize_database(settings.db_abs_path)

# ── Create Core Services ──────────────────────────────────────────────────────
from data.data_manager import DataManager
from services.bot_service import BotService

data_manager = DataManager(settings)
bot_service  = BotService(settings, data_manager)

# ── Launch Qt Application ─────────────────────────────────────────────────────
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

def main():
    # High DPI support (important for 4K displays)
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName(settings.app_name)
    app.setApplicationVersion(settings.version)
    app.setOrganizationName("TradingBotPro")

    # Set default font
    font = QFont("Segoe UI", 10)
    app.setFont(font)

    # Create and show main window (dependency injection)
    from ui.main_window import MainWindow
    window = MainWindow(bot_service, data_manager, settings)
    window.show()

    logger.info("UI launched ✓ — Application ready")

    # Start event loop
    exit_code = app.exec_()

    logger.info(f"Application exited with code {exit_code}")
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
