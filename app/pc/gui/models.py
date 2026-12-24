"""
Silo Ledger — GUI Data Models
Reads from sync/ CSV files and provides Qt model/view data for the dashboard.
"""

import csv
import json
import os
from datetime import date, datetime
from pathlib import Path
from collections import defaultdict

from PySide6.QtCore import (
    QAbstractTableModel, QModelIndex, Qt, QDate, QObject, QRect, Signal
)
from PySide6.QtGui import QColor, QPainter, QPen, QBrush
from PySide6.QtWidgets import QStyledItemDelegate, QStyle


class LedgerData(QObject):
    """
    Central data store that loads all sync/ files and provides
    computed statistics for the GUI tabs.
    Emits data_changed signal when underlying files are reloaded.
    """

    data_changed = Signal()

    def __init__(self, sync_dir: str = "sync"):
        super().__init__()
        self.sync_dir = Path(sync_dir)
        self.config = {}
        self.categories = []
        self.categories_by_id = {}
        self.transactions = []
        self.paychecks = []
        self.tags = []
        self._load_all()

    def _load_json(self, filename: str):
        path = self.sync_dir / filename
        if not path.exists():
            return {}
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _load_csv(self, filename: str):
        path = self.sync_dir / filename
        rows = []
        if not path.exists():
            return rows
        with open(path, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append(row)
        return rows

    def _load_all(self):
        self.config = self._load_json("config.json")
        cat_data = self._load_json("categories.json")
        self.categories = cat_data.get("categories", [])
        self.categories_by_id = {c["id"]: c for c in self.categories}
        self.transactions = self._load_csv("transactions.csv")
        self.paychecks = self._load_csv("paychecks.csv")
        self.tags = self._load_csv("tags.csv")

    def reload(self):
        self._load_all()
        self.data_changed.emit()

    def get_symbol(self) -> str:
        return self.config.get("currency_symbol", "₹")

    def month_bounds(self, target_month=None):
        today = date.today()
        if target_month:
            y, m = map(int, target_month.split("-"))
        else:
            y, m = today.year, today.month
        start_day = int(self.config.get("month_start_day", 1))
        if today.day < start_day:
            if m == 1:
                y -= 1
                m = 12
            else:
                m -= 1
        start = date(y, m, start_day)
        if m == 12:
            next_start = date(y + 1, 1, start_day)
        else:
            next_start = date(y, m + 1, start_day)
        return start, next_start, f"{y:04d}-{m:02d}"

    def filter_month_transactions(self, target_month=None):
        start, end, label = self.month_bounds(target_month)
        result = []
        for t in self.transactions:
            try:
                d = datetime.strptime(t["date"], "%Y-%m-%d").date()
            except Exception:
                continue
            if start <= d < end:
                result.append(t)
        return result, label

    def compute_month_stats(self, target_month=None):
        """Return dict with income, expenses, savings, buckets, envelopes."""
        month_txns, label = self.filter_month_transactions(target_month)
        symbol = self.get_symbol()

        income = sum(float(t["amount"]) for t in month_txns if float(t["amount"]) > 0)
        expenses = [t for t in month_txns if float(t["amount"]) < 0]
        total_spent = sum(abs(float(t["amount"])) for t in expenses)

        savings_target_pct = float(self.config.get("savings_target_pct", 20))
        needs_target_pct = float(self.config.get("needs_target_pct", 50))
        wants_target_pct = float(self.config.get("wants_target_pct", 30))

        savings_done = 0.0
        for p in self.paychecks:
            try:
                d = datetime.strptime(p["date_received"], "%Y-%m-%d").date()
            except Exception:
                continue
            start, _, _ = self.month_bounds(target_month)
            if start <= d < datetime.now().date() and p.get("transfer_status") == "done":
                savings_done += float(p.get("savings_amount", 0))

        post_savings_income = income - savings_done

        bucket_spent = defaultdict(float)
        category_spent = defaultdict(float)
        tag_spent = defaultdict(float)

        for t in expenses:
            amt = abs(float(t["amount"]))
            bucket_spent[t.get("bucket", "unknown")] += amt
            category_spent[t.get("category", "unknown")] += amt
            for tag in [x.strip() for x in (t.get("tags") or "").split(",") if x.strip()]:
                tag_spent[tag] += amt

        # Envelope status
        envelope_status = []
        for c in self.categories:
            if c.get("envelope_capped"):
                cap = float(c.get("monthly_cap") or 0)
                spent = category_spent.get(c["id"], 0)
                remaining = cap - spent
                status = "OK" if remaining > 0 else "EXCEEDED"
                envelope_status.append({
                    "id": c["id"],
                    "name": c["name"],
                    "spent": spent,
                    "cap": cap,
                    "remaining": remaining,
                    "status": status,
                })

        return {
            "label": label,
            "symbol": symbol,
            "income": income,
            "savings_done": savings_done,
            "post_savings_income": post_savings_income,
            "total_spent": total_spent,
            "remaining_pool": post_savings_income - total_spent,
            "savings_target_pct": savings_target_pct,
            "needs_target_pct": needs_target_pct,
            "wants_target_pct": wants_target_pct,
            "bucket_spent": dict(bucket_spent),
            "category_spent": dict(category_spent),
            "tag_spent": dict(tag_spent),
            "envelope_status": envelope_status,
            "month_txns": month_txns,
        }


class TransactionTableModel(QAbstractTableModel):
    """Read-only table model for transactions."""

    HEADERS = ["Date", "Type", "Category", "Bucket", "Amount", "Tags", "Note", "Device"]

    def __init__(self, transactions=None, parent=None):
        super().__init__(parent)
        self._transactions = transactions or []

    def rowCount(self, parent=QModelIndex()) -> int:
        return len(self._transactions)

    def columnCount(self, parent=QModelIndex()) -> int:
        return len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.HEADERS[section]
        return None

    def data(self, index: QModelIndex, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        row = index.row()
        col = index.column()
        if row >= len(self._transactions):
            return None
        t = self._transactions[row]

        if role == Qt.DisplayRole:
            if col == 0:
                return t.get("date", "")
            elif col == 1:
                return t.get("type", "")
            elif col == 2:
                return t.get("category", "")
            elif col == 3:
                return t.get("bucket", "")
            elif col == 4:
                amt = float(t.get("amount", 0))
                sign = "+" if amt > 0 else "−"
                return f"{sign}{abs(amt):,.2f}"
            elif col == 5:
                return t.get("tags", "")
            elif col == 6:
                return t.get("note", "")
            elif col == 7:
                return t.get("device", "")
        elif role == Qt.ForegroundRole and col == 4:
            amt = float(t.get("amount", 0))
            if amt < 0:
                return QColor("#ef4444")
            return QColor("#22c55e")
        return None

    def set_transactions(self, transactions):
        self.beginResetModel()
        self._transactions = transactions
        self.endResetModel()

    def get_transaction(self, row: int):
        if 0 <= row < len(self._transactions):
            return self._transactions[row]
        return None


class CategoryTableModel(QAbstractTableModel):
    HEADERS = ["ID", "Name", "Type", "Bucket", "Envelope Cap", "Monthly Cap"]

    # Pill type mapping for semantic styling
    PILL_CLASSES = {
        "income": "pill-income",
        "expense": "pill-expense",
        "needs": "pill-needs",
        "wants": "pill-wants",
        "savings": "pill-savings",
    }

    def __init__(self, categories=None, parent=None):
        super().__init__(parent)
        self._categories = categories or []

    def rowCount(self, parent=QModelIndex()) -> int:
        return len(self._categories)

    def columnCount(self, parent=QModelIndex()) -> int:
        return len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.HEADERS[section]
        return None

    def data(self, index: QModelIndex, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        row = index.row()
        col = index.column()
        if row >= len(self._categories):
            return None
        c = self._categories[row]

        if role == Qt.DisplayRole:
            if col == 0:
                return c.get("id", "")
            elif col == 1:
                return c.get("name", "")
            elif col == 2:
                return c.get("type", "")
            elif col == 3:
                return c.get("bucket", "")
            elif col == 4:
                return "Yes" if c.get("envelope_capped") else "No"
            elif col == 5:
                cap = c.get("monthly_cap")
                return f"{cap}" if cap is not None else "—"
        elif role == Qt.UserRole + 1:  # Pill class role
            if col == 2:
                return self.PILL_CLASSES.get(c.get("type", ""), "")
            elif col == 3:
                return self.PILL_CLASSES.get(c.get("bucket", ""), "")
        return None

    def set_categories(self, categories):
        self.beginResetModel()
        self._categories = categories
        self.endResetModel()


class PillDelegate(QStyledItemDelegate):
    """Renders pill-styled labels for Type, Bucket, Envelope Cap columns."""

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        pill_class = index.data(Qt.UserRole + 1)
        if pill_class:
            # Map pill class to display properties
            option.displayAlignment = Qt.AlignCenter | Qt.AlignVCenter

    def paint(self, painter, option, index):
        pill_class = index.data(Qt.UserRole + 1)
        value = index.data(Qt.DisplayRole)

        if pill_class and value:
            # Draw pill background
            pill_rect = QRect(option.rect)
            pill_rect.adjust(2, 2, -2, -2)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            # Extract colors from pill class
            pill_colors = {
                "pill-income": ("#22c55e", "#22c55e", "#ffffff"),
                "pill-expense": ("#ef4444", "#ef4444", "#ffffff"),
                "pill-needs": ("#3b82f6", "#3b82f6", "#ffffff"),
                "pill-wants": ("#f59e0b", "#f59e0b", "#ffffff"),
                "pill-savings": ("#22c55e", "#22c55e", "#ffffff"),
            }
            bg_color, border_color, text_color = pill_colors.get(
                pill_class, ("#334155", "#334155", "#f1f5f9")
            )

            painter.setPen(QPen(QColor(border_color), 1))
            painter.setBrush(QBrush(QColor(bg_color)))
            painter.drawRoundedRect(pill_rect, 10, 10)

            # Draw text
            painter.setPen(QColor(text_color))
            painter.setFont(option.font)
            painter.drawText(pill_rect, Qt.AlignCenter, str(value))
        else:
            super().paint(painter, option, index)

    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        size.setHeight(max(size.height(), 24))
        size.setWidth(max(size.width(), 60))
        return size


class TagTableModel(QAbstractTableModel):
    HEADERS = ["Name", "Category Hint", "Times Used", "Created At"]

    def __init__(self, tags=None, parent=None):
        super().__init__(parent)
        self._tags = tags or []

    def rowCount(self, parent=QModelIndex()) -> int:
        return len(self._tags)

    def columnCount(self, parent=QModelIndex()) -> int:
        return len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.HEADERS[section]
        return None

    def data(self, index: QModelIndex, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        row = index.row()
        col = index.column()
        if row >= len(self._tags):
            return None
        t = self._tags[row]

        if role == Qt.DisplayRole:
            if col == 0:
                return t.get("name", "")
            elif col == 1:
                return t.get("category_hint", "")
            elif col == 2:
                return t.get("times_used", "")
            elif col == 3:
                return t.get("created_at", "")
        return None

    def set_tags(self, tags):
        self.beginResetModel()
        self._tags = tags
        self.endResetModel()
