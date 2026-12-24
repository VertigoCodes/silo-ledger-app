"""
Silo Ledger — Main Window
Tabbed dashboard with sidebar navigation.
"""

import os
from pathlib import Path

from PySide6.QtWidgets import (
    QMainWindow, QTabWidget, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QSizePolicy, QApplication
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QPixmap

from app.pc.gui.models import LedgerData
from app.pc.gui.styles import get_stylesheet
from app.pc.gui.dashboard_tab import DashboardTab
from app.pc.gui.transactions_tab import TransactionsTab
from app.pc.gui.schema_tab import SchemaTab
from app.pc.gui.sync_tab import SyncTab


class MainWindow(QMainWindow):
    def __init__(self, logo_path: str = None):
        super().__init__()
        self.setWindowTitle("Silo Ledger — Personal Finance Manager")
        self.resize(1200, 800)

        # Window icon (logo)
        if logo_path and Path(logo_path).exists():
            self.setWindowIcon(QIcon(logo_path))

        self.dark_mode = True
        self.ledger = LedgerData(sync_dir="sync")

        self._build_ui()
        self._apply_theme()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Header bar
        header = QFrame()
        header.setObjectName("card")
        header.setFixedHeight(64)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(12, 0, 12, 0)
        header_layout.setSpacing(12)
        header_layout.setAlignment(Qt.AlignVCenter)

        # Logo + app name
        self.logo_lbl = QLabel()
        self.logo_lbl.setFixedSize(28, 28)
        self.logo_lbl.setScaledContents(True)
        logo_path = "app/pc/gui/resources/logo.png"
        if Path(logo_path).exists():
            pixmap = QPixmap(logo_path).scaled(28, 28, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.logo_lbl.setPixmap(pixmap)
        else:
            # Fallback: show letter "S" when no logo
            self.logo_lbl.setText("S")
            self.logo_lbl.setStyleSheet(
                "background: #10b981; color: #fff; border-radius: 6px; "
                "font-weight: 800; font-size: 14px; text-align: center;"
            )
            self.logo_lbl.setAlignment(Qt.AlignCenter)
        header_layout.addWidget(self.logo_lbl)

        app_name = QLabel("Silo Ledger")
        app_name.setStyleSheet("font-size: 18px; font-weight: 700; color: #f1f5f9;")
        app_name.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        app_name.setAlignment(Qt.AlignVCenter)
        header_layout.addWidget(app_name)
        header_layout.addStretch()

        # Theme toggle
        self.btn_theme = QPushButton("☀️ Light" if self.dark_mode else "🌙 Dark")
        self.btn_theme.setObjectName("btn-compact")
        self.btn_theme.clicked.connect(self.toggle_theme)
        header_layout.addWidget(self.btn_theme)

        main_layout.addWidget(header)

        # Tab widget
        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.North)
        self.tabs.setDocumentMode(True)

        self.dashboard_tab = DashboardTab(self.ledger)
        self.transactions_tab = TransactionsTab(self.ledger)
        self.schema_tab = SchemaTab(self.ledger)
        self.sync_tab = SyncTab(self.ledger)

        self.tabs.addTab(self.dashboard_tab, "📊 Dashboard")
        self.tabs.addTab(self.transactions_tab, "💳 Transactions")
        self.tabs.addTab(self.schema_tab, "📋 Schema")
        self.tabs.addTab(self.sync_tab, "🔄 Sync")

        main_layout.addWidget(self.tabs)

        # Status bar
        self.statusBar().showMessage("Ready")
        self.statusBar().setStyleSheet("color: #94a3b8; font-size: 12px;")

    def _apply_theme(self):
        self.setStyleSheet(get_stylesheet(dark_mode=self.dark_mode))
        self.btn_theme.setText("☀️ Light" if self.dark_mode else "🌙 Dark")

    def toggle_theme(self):
        self.dark_mode = not self.dark_mode
        self._apply_theme()

    def refresh_all(self):
        self.dashboard_tab.refresh()
        self.transactions_tab.refresh()
        self.schema_tab.refresh()
        self.sync_tab.refresh_paychecks()
        self.sync_tab.refresh_backups()
        self.statusBar().showMessage("Data refreshed", 3000)
