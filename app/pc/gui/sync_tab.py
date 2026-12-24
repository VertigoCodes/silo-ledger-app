"""
Silo Ledger — Sync Tab
Manual sync trigger, backup manager, paycheck log.
"""

import os
import subprocess
import sys
from pathlib import Path
from datetime import date, datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QGroupBox,
    QTableView, QHeaderView, QTextEdit, QFileDialog, QMessageBox, QScrollArea
)
from PySide6.QtCore import Qt, QThread, QUrl
from PySide6.QtGui import QDesktopServices

from app.pc.gui.workers import SyncWorker, ReloadWorker


class SyncTab(QWidget):
    """Sync status, manual sync, backups, paycheck log."""

    def __init__(self, ledger_data, parent=None):
        super().__init__(parent)
        self.ledger = ledger_data
        self.sync_worker = None
        self.reload_worker = None
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        title = QLabel("Sync & Backups")
        title.setStyleSheet("font-size: 24px; font-weight: 700; color: #f1f5f9;")
        layout.addWidget(title)

        # ── Cloud Sync section ──
        sync_group = QGroupBox("Cloud Sync")
        sync_layout = QVBoxLayout(sync_group)

        # Buttons side by side
        btn_row = QHBoxLayout()
        self.btn_sync = QPushButton("Sync Now (MongoDB → CSV)")
        self.btn_sync.setObjectName("success")
        self.btn_sync.clicked.connect(self.start_sync)
        self.btn_reload = QPushButton("Reload Local Data")
        self.btn_reload.clicked.connect(self.start_reload)
        btn_row.addWidget(self.btn_sync)
        btn_row.addWidget(self.btn_reload)
        btn_row.addStretch()
        sync_layout.addLayout(btn_row)

        # Taller log section
        self.sync_log = QTextEdit()
        self.sync_log.setMinimumHeight(250)
        self.sync_log.setMaximumHeight(400)
        self.sync_log.setPlaceholderText("Sync status will appear here...")
        sync_layout.addWidget(self.sync_log)

        layout.addWidget(sync_group)

        # ── Lower sections side by side ──
        lower_row = QHBoxLayout()
        lower_row.setSpacing(16)

        # Monthly Backups (left)
        backup_group = QGroupBox("Monthly Backups")
        backup_layout = QVBoxLayout(backup_group)

        self.btn_export = QPushButton("Export Backup (CSV + PDF)")
        self.btn_export.clicked.connect(self.export_backup)
        backup_layout.addWidget(self.btn_export)

        # Backup path display
        self.backup_path_label = QLabel()
        self.backup_path_label.setWordWrap(True)
        self.backup_path_label.setStyleSheet(
            "font-size: 11px; color: #94a3b8; padding: 6px; "
            "background: #1e293b; border: 1px solid #334155; border-radius: 6px;"
        )
        self._update_backup_path()
        backup_layout.addWidget(self.backup_path_label)

        # Open folder button
        self.btn_open_folder = QPushButton("Open Backups Folder")
        self.btn_open_folder.clicked.connect(self.open_backups_folder)
        backup_layout.addWidget(self.btn_open_folder)

        lower_row.addWidget(backup_group, stretch=1)

        # Paycheck Log (right)
        pay_group = QGroupBox("Paycheck Log (Last 10)")
        pay_layout = QVBoxLayout(pay_group)
        self.pay_table = QTableView()
        self.pay_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        pay_layout.addWidget(self.pay_table)
        lower_row.addWidget(pay_group, stretch=1)

        layout.addLayout(lower_row)
        layout.addStretch()

    def _update_backup_path(self):
        backups_dir = Path("backups").resolve()
        self.backup_path_label.setText(f"📁 Backups stored at:\n{backups_dir}")

    def open_backups_folder(self):
        backups_dir = Path("backups").resolve()
        backups_dir.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(str(backups_dir))
        elif sys.platform == "darwin":
            subprocess.run(["open", str(backups_dir)], check=False)
        else:
            subprocess.run(["xdg-open", str(backups_dir)], check=False)

    def start_sync(self):
        mongo_uri = os.environ.get("MONGODB_URI")
        if not mongo_uri:
            self.sync_log.append("❌ MONGODB_URI not set. Set it and restart the app.")
            return

        self.btn_sync.setEnabled(False)
        self.sync_log.append("⏳ Starting sync...")

        self.sync_worker = SyncWorker(
            sync_dir=self.ledger.sync_dir,
            mongo_uri=mongo_uri,
            db_name=os.environ.get("DB_NAME", "silo_ledger"),
            export_format="none",
        )
        self.sync_worker.progress.connect(self._on_sync_progress)
        self.sync_worker.finished.connect(self._on_sync_finished)
        self.sync_worker.start()

    def _on_sync_progress(self, msg: str):
        self.sync_log.append(msg)

    def _on_sync_finished(self, success: bool, msg: str):
        self.btn_sync.setEnabled(True)
        prefix = "✅" if success else "❌"
        self.sync_log.append(f"{prefix} {msg}")
        if success:
            self.start_reload()
            self._update_backup_path()
            self.refresh_backups()

    def start_reload(self):
        self.btn_reload.setEnabled(False)
        self.sync_log.append("🔄 Reloading local data...")

        self.reload_worker = ReloadWorker(self.ledger)
        self.reload_worker.finished.connect(self._on_reload_finished)
        self.reload_worker.start()

    def _on_reload_finished(self, ledger_data):
        self.btn_reload.setEnabled(True)
        self.sync_log.append("✅ Local data reloaded.")
        self.refresh_paychecks()
        self.refresh_backups()

    def export_backup(self):
        stats = self.ledger.compute_month_stats()
        label = stats["label"]
        self.sync_log.append(f"📦 Exporting backup for {label}...")

        import csv
        from app.shared.helpers import fmt
        symbol = stats["symbol"]
        backups_dir = Path("backups")
        backups_dir.mkdir(parents=True, exist_ok=True)
        filename = backups_dir / f"snapshot_{label}.csv"

        try:
            with open(filename, "w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f, lineterminator="\n")
                writer.writerow(["Month", label])
                writer.writerow(["Income", f"{stats['income']:.2f}"])
                writer.writerow(["Savings Transferred", f"{stats['savings_done']:.2f}"])
                writer.writerow(["Post-Savings Pool", f"{stats['post_savings_income']:.2f}"])
                writer.writerow(["Total Expenses", f"{stats['total_spent']:.2f}"])
                writer.writerow(["Remaining Pool", f"{stats['remaining_pool']:.2f}"])
                writer.writerow([])
                writer.writerow(["Date", "Type", "Category", "Bucket", "Amount", "Tags", "Note", "Device"])
                for t in sorted(stats["month_txns"], key=lambda x: x["date"]):
                    writer.writerow([
                        t.get("date", ""),
                        t.get("type", ""),
                        t.get("category", ""),
                        t.get("bucket", ""),
                        t.get("amount", ""),
                        t.get("tags", ""),
                        t.get("note", ""),
                        t.get("device", ""),
                    ])
            self.sync_log.append(f"✅ Exported CSV: {filename.name}")
            self.refresh_backups()
        except Exception as e:
            self.sync_log.append(f"❌ Export failed: {str(e)}")

    def refresh_paychecks(self):
        paychecks = self.ledger.paychecks[-10:] if self.ledger.paychecks else []
        # Simple display — could use a table model but keeping it minimal for now
        self.sync_log.append(f"📋 {len(paychecks)} paycheck(s) on record.")

    def refresh_backups(self):
        backups_dir = Path("backups")
        files = sorted(backups_dir.glob("snapshot_*")) if backups_dir.exists() else []
        self.sync_log.append(f"💾 {len(files)} backup file(s) in backups/.")
        self._update_backup_path()
