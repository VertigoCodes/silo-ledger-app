"""
Silo Ledger — GUI Background Workers
Runs sync and export logic in QThread so the UI stays responsive.
"""

import csv
from datetime import datetime
from pathlib import Path
from collections import defaultdict

from PySide6.QtCore import QThread, Signal

from app.shared.helpers import (
    load_json,
    load_csv,
    append_csv_rows,
    validate_transaction,
    month_bounds,
    fmt,
)


class SyncWorker(QThread):
    """Fetches pending MongoDB transactions, appends to CSV, exports backups."""

    progress = Signal(str)
    finished = Signal(bool, str)

    def __init__(self, sync_dir: str = "sync", backups_dir: str = "backups",
                 mongo_uri: str = None, db_name: str = "silo_ledger",
                 export_format: str = "none"):
        super().__init__()
        self.sync_dir = Path(sync_dir)
        self.backups_dir = Path(backups_dir)
        self.mongo_uri = mongo_uri
        self.db_name = db_name
        self.export_format = export_format

    def run(self):
        try:
            self.progress.emit("Connecting to MongoDB staging...")

            from pymongo import MongoClient
            client = MongoClient(self.mongo_uri)
            db = client[self.db_name]
            collection = db["pending_transactions"]
            docs = list(collection.find({"synced": False}, {"_id": 0}))
            client.close()

            self.progress.emit(f"Found {len(docs)} pending transaction(s).")

            if not docs:
                self.finished.emit(True, "No pending transactions to sync.")
                return

            config = load_json(self.sync_dir / "config.json")
            cat_data = load_json(self.sync_dir / "categories.json")
            categories = cat_data.get("categories", [])
            categories_by_id = {c["id"]: c for c in categories}
            symbol = config.get("currency_symbol", "₹")

            txn_fieldnames = ["id", "date", "type", "category", "bucket", "amount",
                              "tags", "note", "device", "created_at"]
            valid_rows = []
            synced_ids = []

            for doc in docs:
                row_for_csv = dict(doc)
                if isinstance(row_for_csv.get("tags"), list):
                    row_for_csv["tags"] = ",".join(row_for_csv["tags"])
                ok, err = validate_transaction(row_for_csv, categories_by_id)
                if ok:
                    valid_rows.append(row_for_csv)
                    synced_ids.append(doc["id"])

            if valid_rows:
                append_csv_rows(self.sync_dir / "transactions.csv", valid_rows, txn_fieldnames)
                self.progress.emit(f"Appended {len(valid_rows)} row(s) to transactions.csv")

            client = MongoClient(self.mongo_uri)
            db = client[self.db_name]
            collection = db["pending_transactions"]
            collection.update_many(
                {"id": {"$in": synced_ids}},
                {"$set": {"synced": True}},
            )
            client.close()
            self.progress.emit(f"Marked {len(synced_ids)} transaction(s) as synced.")

            transactions = load_csv(self.sync_dir / "transactions.csv")
            paychecks = load_csv(self.sync_dir / "paychecks.csv")

            start, end, month_label = month_bounds(config)
            month_txns = []
            for t in transactions:
                try:
                    d = datetime.strptime(t["date"], "%Y-%m-%d").date()
                except Exception:
                    continue
                if start <= d < end:
                    month_txns.append(t)

            income = sum(float(t["amount"]) for t in month_txns if float(t["amount"]) > 0)
            expenses = [t for t in month_txns if float(t["amount"]) < 0]
            total_spent = sum(abs(float(t["amount"])) for t in expenses)

            savings_target_pct = float(config.get("savings_target_pct", 20))
            needs_target_pct = float(config.get("needs_target_pct", 50))
            wants_target_pct = float(config.get("wants_target_pct", 30))

            savings_done = 0.0
            for p in paychecks:
                try:
                    d = datetime.strptime(p["date_received"], "%Y-%m-%d").date()
                except Exception:
                    continue
                if start <= d < end and p.get("transfer_status") == "done":
                    savings_done += float(p.get("savings_amount", 0))

            post_savings_income = income - savings_done

            bucket_spent = defaultdict(float)
            category_spent = defaultdict(float)
            for t in expenses:
                amt = abs(float(t["amount"]))
                bucket_spent[t.get("bucket", "unknown")] += amt
                category_spent[t.get("category", "unknown")] += amt

            envelope_status = []
            capped = [c for c in categories if c.get("envelope_capped")]
            for c in capped:
                cap = float(c.get("monthly_cap") or 0)
                spent = category_spent.get(c["id"], 0)
                remaining = cap - spent
                status = "OK" if remaining > 0 else "EXCEEDED"
                envelope_status.append({
                    "name": c["name"],
                    "spent": spent,
                    "cap": cap,
                    "remaining": remaining,
                    "status": status,
                })

            if self.export_format in ("csv", "both"):
                self._export_csv_backup(month_label, month_txns, income, savings_done,
                                        total_spent, post_savings_income)
            if self.export_format in ("pdf", "both"):
                try:
                    self._export_pdf_backup(month_label, config, categories, month_txns,
                                            income, savings_done, total_spent,
                                            post_savings_income, bucket_spent,
                                            category_spent, envelope_status)
                except ImportError:
                    self.progress.emit("PDF export skipped: reportlab not installed.")
            if self.export_format == "none":
                self.progress.emit("Backup export skipped (use Export Backup button to save)")

            summary = (f"Sync complete. {len(valid_rows)} transaction(s) added. "
                       f"Remaining pool: {fmt(post_savings_income - total_spent, symbol)}")
            self.finished.emit(True, summary)

        except Exception as e:
            self.finished.emit(False, f"Sync failed: {str(e)}")

    def _export_csv_backup(self, month_label, transactions, income, savings_done,
                           total_spent, post_savings_income):
        self.backups_dir.mkdir(parents=True, exist_ok=True)
        filename = self.backups_dir / f"snapshot_{month_label}.csv"
        with open(filename, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(["Month", month_label])
            writer.writerow(["Income", f"{income:.2f}"])
            writer.writerow(["Savings Transferred", f"{savings_done:.2f}"])
            writer.writerow(["Post-Savings Pool", f"{post_savings_income:.2f}"])
            writer.writerow(["Total Expenses", f"{total_spent:.2f}"])
            writer.writerow(["Remaining Pool", f"{post_savings_income - total_spent:.2f}"])
            writer.writerow([])
            writer.writerow(["Date", "Type", "Category", "Bucket", "Amount", "Tags", "Note", "Device"])
            for t in sorted(transactions, key=lambda x: x["date"]):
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
        self.progress.emit(f"Exported CSV backup: {filename.name}")

    def _export_pdf_backup(self, month_label, config, categories, transactions,
                           income, savings_done, total_spent, post_savings_income,
                           bucket_spent, category_spent, envelope_status):
        from reportlab.lib.pagesizes import letter
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet

        self.backups_dir.mkdir(parents=True, exist_ok=True)
        filename = self.backups_dir / f"snapshot_{month_label}.pdf"

        symbol = config.get("currency_symbol", "₹")
        styles = getSampleStyleSheet()
        doc = SimpleDocTemplate(str(filename), pagesize=letter)
        story = []

        story.append(Paragraph(f"Silo Ledger — Monthly Snapshot: {month_label}", styles["Title"]))
        story.append(Spacer(1, 12))

        summary_data = [
            ["Metric", "Amount"],
            ["Income", fmt(income, symbol)],
            ["Savings Transferred", fmt(savings_done, symbol)],
            ["Post-Savings Pool", fmt(post_savings_income, symbol)],
            ["Total Expenses", fmt(total_spent, symbol)],
            ["Remaining Pool", fmt(post_savings_income - total_spent, symbol)],
        ]
        summary_table = Table(summary_data, colWidths=[200, 100])
        summary_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ]))
        story.append(summary_table)
        story.append(Spacer(1, 16))

        story.append(Paragraph("Envelope Caps", styles["Heading2"]))
        env_data = [["Category", "Spent", "Cap", "Remaining", "Status"]]
        for c in envelope_status:
            env_data.append([
                c["name"],
                fmt(c["spent"], symbol),
                fmt(c["cap"], symbol),
                fmt(c["remaining"], symbol),
                c["status"],
            ])
        env_table = Table(env_data, colWidths=[130, 70, 70, 70, 60])
        env_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ]))
        story.append(env_table)
        story.append(Spacer(1, 16))

        story.append(Paragraph("Recent Transactions", styles["Heading2"]))
        txn_data = [["Date", "Type", "Category", "Amount", "Tags"]]
        for t in sorted(transactions, key=lambda x: x["date"], reverse=True)[:20]:
            txn_data.append([
                t.get("date", ""),
                t.get("type", ""),
                t.get("category", ""),
                fmt(abs(float(t.get("amount", 0))), symbol),
                t.get("tags", ""),
            ])
        txn_table = Table(txn_data, colWidths=[70, 60, 120, 80, 100], repeatRows=1)
        txn_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ]))
        story.append(txn_table)

        doc.build(story)
        self.progress.emit(f"Exported PDF backup: {filename.name}")


class ReloadWorker(QThread):
    """Reloads CSV/JSON data from sync/ folder."""

    finished = Signal(object)

    def __init__(self, ledger_data):
        super().__init__()
        self.ledger_data = ledger_data

    def run(self):
        self.ledger_data.reload()
        self.finished.emit(self.ledger_data)
