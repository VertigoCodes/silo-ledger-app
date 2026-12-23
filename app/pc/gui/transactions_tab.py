"""
Silo Ledger — Transactions Tab (Skeleton)
Full transaction table with filters comes in M2.
"""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel


class TransactionsTab(QWidget):
    """Placeholder for the transactions table (M2 milestone)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)

        label = QLabel("Transactions Table — Coming in M2")
        label.setStyleSheet(
            "font-size: 18px; color: #94a3b8; font-style: italic;"
        )
        label.setAlignment(__import__("PySide6.QtCore", fromlist=["Qt"]).Qt.AlignCenter)
        layout.addWidget(label)
