"""
Silo Ledger — Sync Tab
Manual sync trigger, backup manager, paycheck log.
"""

import os
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QGroupBox,
    QTableView, QHeaderView, QFileDialog, QMessageBox, QTextEdit
)
from PySide6.QtCore import Qt, QThread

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

        # Sync section
        sync_group = QGroupBox("Cloud Sync")
        sync_layout = QVBoxLayout(sync_group)

        self.btn_sync = QPushButton("Sync Now (MongoDB → CSV)")
        self.btn_sync.setObjectName("success")
        self.btn_sync.clicked.connect(self.start_sync)
        sync_layout.addWidget(self.btn_sync)

        self.btn_reload = QPushButton("Reload Local Data")
        self.btn_reload.clicked.connect(self.start_reload)
        sync_layout.addWidget(self.btn_reload)

        self.sync_log = QTextEdit()
        self.sync_log.setMaximumHeight(150)
        self.sync_log.setPlaceholderText("Sync status will appear here...")
        sync_layout.addWidget(self.sync_log)

        layout.addWidget(sync_group)

        # Backup section
        backup_group = QGroupBox("Monthly Backups")
        backup_layout = QVBoxLayout(backup_group)

        self.btn_backup = QPushButton("Export Current Month (CSV + PDF)")
        self.btn_backup.clicked.connect(self.export_backup)
        backup_layout.addWidget(self.btn_backup)

        self.backup_list = QTableView()
        self.backup_list.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        backup_layout.addWidget(self.backup_list)

        layout.addWidget(backup_group)

        # Paycheck section
        pay_group = QGroupBox("Paycheck Log (Last 10)")
        pay_layout = QVBoxLayout(pay_group)
        self.pay_table = QTableView()
        self.pay_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        pay_layout.addWidget(self.pay_table)
        layout.addWidget(pay_group)

        layout.addStretch()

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
            export_format="both",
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
        from datetime import date
        stats = self.ledger.compute_month_stats()
        label = stats["label"]
        self.sync_log.append(f"📦 Exporting backup for {label}...")

        # The SyncWorker already exports; here we just trigger a lightweight CSV export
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
            self.sync_log.append(f"✅ Exported: {filename.name}")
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
        # Minimal: just log count
        self.sync_log.append(f"💾 {len(files)} backup file(s) in backups/.")
