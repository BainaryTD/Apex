"""
main.py
────────
Trading Bot Pro — Application Entry Point / จุดเริ่มต้นแอปพลิเคชัน

Boot sequence (ลำดับการทำงาน):
1. (หนึ่ง) Load settings from .env / โหลดการตั้งค่าจากไฟล์ .env
2. (สอง) Setup logging / ตั้งค่าระบบจัดการ Log
3. (สาม) Initialize database (create tables if needed) / เริ่มต้นฐานข้อมูล (สร้างตารางหากยังไม่มี)
4. (สี่) Create DataManager / สร้างส่วนจัดการข้อมูล (DataManager)
5. (ห้า) Create BotService / สร้างบริการหลักของบอท (BotService)
6. (หก) Start PyQt5 application / เริ่มการทำงานแอปพลิเคชัน PyQt5
7. (เจ็ด) Show MainWindow / แสดงหน้าต่างหลัก (MainWindow)
8. (แปด) Clean shutdown on exit / ทำความสะอาดระบบก่อนจบการทำงาน

Run with (วิธีรัน):
    python main.py

Requirements (สิ่งที่ต้องติดตั้ง):
    pip install -r requirements.txt
"""

import sys
import os

# ── 1. (หนึ่ง) Ensure project root is on path / ตรวจสอบเส้นทางโฟลเดอร์ให้ถูกต้อง ────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ── 2. (สอง) Load settings FIRST (before any module imports that read settings) / โหลดการตั้งค่าเป็นอันดับแรก ─────────
from config.settings import settings

# ── 3. (สาม) Setup logging SECOND / ตั้งค่าระบบจัดการ Log เป็นอันดับที่สอง ──────────────────────────────────────────
from utils.logger import get_logger
logger = get_logger("main")
logger.info(f"Starting {settings.app_name} {settings.version}")
logger.info(f"Mode: {settings.app_mode.upper()} | Python: {sys.version.split()[0]}")

# ── 4. (สี่) Initialize Database / เริ่มต้นระบบฐานข้อมูล ─────────────────────────────────────────────────────────
from database.connection import initialize_database
initialize_database(settings.db_abs_path)

# ── 5. (ห้า) Create Core Services / สร้างบริการหลักทั้งหมด ──────────────────────────────────────────────────────
from data.data_manager import DataManager
from services.bot_service import BotService

data_manager = DataManager(settings)
bot_service  = BotService(settings, data_manager)

# ── 6. (หก) Launch Qt Application / เรียกใช้งานแอปพลิเคชัน Qt ─────────────────────────────────────────────────────
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QLocale
from PyQt5.QtGui import QFont

def main():
    # Force application-wide English locale to use standard Arabic numerals (123) instead of local system digits (e.g. ๑๒๓)
    QLocale.setDefault(QLocale(QLocale.English, QLocale.UnitedStates))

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
