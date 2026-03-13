"""
ui/widgets/stat_card.py
────────────────────────
Reusable stat card widget for dashboard metrics.
Shows: title, value, optional subtitle/change indicator.
"""

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout
from PyQt5.QtCore import Qt


class StatCard(QWidget):
    """
    A card widget showing a KPI metric with title and value.
    
    Example:
        card = StatCard("Total Balance", "$10,240.50", change="+2.4%", positive=True)
    """

    def __init__(
        self,
        title: str,
        value: str = "—",
        change: str = "",
        positive: bool = True,
        parent=None
    ):
        super().__init__(parent)
        self.setObjectName("card")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(4)

        # Title
        self.title_label = QLabel(title.upper())
        self.title_label.setObjectName("card_title")
        layout.addWidget(self.title_label)

        # Value
        self.value_label = QLabel(value)
        self.value_label.setObjectName("card_value")
        self.value_label.setStyleSheet("font-size: 22px; font-weight: bold;")
        layout.addWidget(self.value_label)

        # Change indicator (optional)
        if change:
            self.change_label = QLabel(change)
            color = "#3fb950" if positive else "#f85149"
            self.change_label.setStyleSheet(f"color: {color}; font-size: 12px;")
            layout.addWidget(self.change_label)
        else:
            self.change_label = None

        self.setMinimumHeight(90)

    def update_value(self, value: str, color: str = "#e6edf3"):
        """Update the displayed value and optional color."""
        self.value_label.setText(value)
        self.value_label.setStyleSheet(
            f"font-size: 22px; font-weight: bold; color: {color};"
        )

    def update_change(self, change: str, positive: bool = True):
        """Update change indicator text."""
        if self.change_label:
            self.change_label.setText(change)
            color = "#3fb950" if positive else "#f85149"
            self.change_label.setStyleSheet(f"color: {color}; font-size: 12px;")
