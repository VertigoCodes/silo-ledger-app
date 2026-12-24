"""
Silo Ledger — Transactions Tab (M2)
Full transaction table with filters: date range, category, tag, amount, text search.
"""

import csv
from datetime import date, datetime
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableView,
    QHeaderView, QLineEdit, QDateEdit, QComboBox, QDoubleSpinBox, QCheckBox,
    QGroupBox, QFrame, QMenu, QMessageBox, QFileDialog, QScrollArea,
    QSizePolicy, QGridLayout
)
from PySide6.QtCore import (
    Qt, QDate, QSortFilterProxyModel, QAbstractTableModel, Signal
)
from PySide6.QtGui import QColor, QAction

from app.pc.gui.models import LedgerData


class TransactionTableModel(QAbstractTableModel):
    """Table model for transactions with filtering support."""

    HEADERS = ["Date", "Type", "Category", "Bucket", "Amount", "Tags", "Note", "Device"]

    def __init__(self, transactions=None, parent=None):
        super().__init__(parent)
        self._transactions = transactions or []
        self._filtered = list(self._transactions)

    def rowCount(self, parent=None) -> int:
        return len(self._filtered)

    def columnCount(self, parent=None) -> int:
        return len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.HEADERS[section]
        return None

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        row = index.row()
        col = index.column()
        if row >= len(self._filtered):
            return None
        t = self._filtered[row]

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
        elif role == Qt.TextAlignmentRole and col == 4:
            return Qt.AlignRight | Qt.AlignVCenter
        return None

    def set_transactions(self, transactions):
        self.beginResetModel()
        self._transactions = transactions
        self._filtered = list(self._transactions)
        self.endResetModel()

    def filter_transactions(self, transactions, tag_filter=None, category_filter=None,
                            date_from=None, date_to=None, min_amount=None,
                            max_amount=None, text_search=None):
        """Filter transactions and update the model."""
        self.beginResetModel()
        self._transactions = transactions
        result = []

        for t in transactions:
            # Tag filter
            if tag_filter:
                tags = [x.strip() for x in (t.get("tags") or "").split(",") if x.strip()]
                if tag_filter not in tags:
                    continue

            # Category filter
            if category_filter and t.get("category") != category_filter:
                continue

            # Date range
            if date_from or date_to:
                try:
                    t_date = datetime.strptime(t.get("date", ""), "%Y-%m-%d").date()
                except Exception:
                    continue
                if date_from and t_date < date_from:
                    continue
                if date_to and t_date > date_to:
                    continue

            # Amount range
            amt = abs(float(t.get("amount", 0)))
            if min_amount is not None and amt < min_amount:
                continue
            if max_amount is not None and amt > max_amount:
                continue

            # Text search
            if text_search:
                search = text_search.lower()
                searchable = f"{t.get('category', '')} {t.get('note', '')} {t.get('tags', '')} {t.get('bucket', '')}".lower()
                if search not in searchable:
                    continue

            result.append(t)

        self._filtered = result
        self.endResetModel()

    def get_transaction(self, row: int):
        if 0 <= row < len(self._filtered):
            return self._filtered[row]
        return None


class TransactionsTab(QWidget):
    """Full transaction table with filters (M2)."""

    def __init__(self, ledger_data, parent=None):
        super().__init__(parent)
        self.ledger = ledger_data
        self.model = TransactionTableModel()
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Title
        title_bar = QHBoxLayout()
        title = QLabel("Transactions")
        title.setStyleSheet("font-size: 20px; font-weight: 700; color: #f1f5f9;")
        title_bar.addWidget(title)
        title_bar.addStretch()

        self.btn_add_txn = QPushButton("+ Add Transaction")
        self.btn_add_txn.setObjectName("btn-compact")
        self.btn_add_txn.clicked.connect(self._on_add_txn)
        title_bar.addWidget(self.btn_add_txn)

        layout.addLayout(title_bar)

        # Filter bar - wrapping grid layout
        filter_group = QGroupBox("Filters")
        filter_layout = QGridLayout(filter_group)
        filter_layout.setHorizontalSpacing(10)
        filter_layout.setVerticalSpacing(8)
        filter_layout.setContentsMargins(10, 12, 10, 12)

        # Row 1: Search + Category + Tag
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Search merchant, notes, category...")
        self.txt_search.textChanged.connect(self.apply_filters)
        self.txt_search.setMinimumWidth(200)
        filter_layout.addWidget(QLabel("Search:"), 0, 0)
        filter_layout.addWidget(self.txt_search, 0, 1)

        self.cmb_category = QComboBox()
        self.cmb_category.addItem("All Categories")
        self.cmb_category.currentTextChanged.connect(self.apply_filters)
        self.cmb_category.setMinimumWidth(140)
        filter_layout.addWidget(QLabel("Category:"), 0, 2)
        filter_layout.addWidget(self.cmb_category, 0, 3)

        self.cmb_tag = QComboBox()
        self.cmb_tag.addItem("All Tags")
        self.cmb_tag.currentTextChanged.connect(self.apply_filters)
        self.cmb_tag.setMinimumWidth(140)
        filter_layout.addWidget(QLabel("Tag:"), 0, 4)
        filter_layout.addWidget(self.cmb_tag, 0, 5)

        # Row 2: Date range + Amount range
        self.dt_from = QDateEdit()
        self.dt_from.setCalendarPopup(True)
        self.dt_from.setDate(QDate.currentDate().addMonths(-1))
        self.dt_from.dateChanged.connect(self.apply_filters)
        self.dt_from.setMinimumWidth(130)
        filter_layout.addWidget(QLabel("From:"), 1, 0)
        filter_layout.addWidget(self.dt_from, 1, 1)

        self.dt_to = QDateEdit()
        self.dt_to.setCalendarPopup(True)
        self.dt_to.setDate(QDate.currentDate())
        self.dt_to.dateChanged.connect(self.apply_filters)
        self.dt_to.setMinimumWidth(130)
        filter_layout.addWidget(QLabel("To:"), 1, 2)
        filter_layout.addWidget(self.dt_to, 1, 3)

        self.spn_min = QDoubleSpinBox()
        self.spn_min.setRange(0, 999999999)
        self.spn_min.setDecimals(2)
        self.spn_min.setSpecialValueText("0")
        self.spn_min.setMinimumWidth(130)
        self.spn_min.valueChanged.connect(self.apply_filters)
        filter_layout.addWidget(QLabel("Min Amt:"), 1, 4)
        filter_layout.addWidget(self.spn_min, 1, 5)

        self.spn_max = QDoubleSpinBox()
        self.spn_max.setRange(0, 999999999)
        self.spn_max.setDecimals(2)
        self.spn_max.setSpecialValueText("No Max")
        self.spn_max.setMinimumWidth(130)
        self.spn_max.setValue(999999999)
        self.spn_max.valueChanged.connect(self.apply_filters)
        filter_layout.addWidget(QLabel("Max Amt:"), 1, 6)
        filter_layout.addWidget(self.spn_max, 1, 7)

        # Row 3: Action buttons + filter count
        actions_row = QHBoxLayout()
        actions_row.setSpacing(8)

        self.btn_clear_filters = QPushButton("Reset Filters")
        self.btn_clear_filters.setObjectName("btn-outline")
        self.btn_clear_filters.setEnabled(False)
        self.btn_clear_filters.clicked.connect(self.clear_filters)
        actions_row.addWidget(self.btn_clear_filters)

        self.filter_count_lbl = QLabel("0 filters active")
        self.filter_count_lbl.setStyleSheet("font-size: 11px; color: #94a3b8; background: transparent;")
        actions_row.addWidget(self.filter_count_lbl)

        actions_row.addStretch()

        # Quick preset chips
        chips_layout = QHBoxLayout()
        chips_layout.setSpacing(6)

        self.chip_this_month = QLabel("This Month")
        self.chip_this_month.setObjectName("filter-chip")
        self.chip_this_month.setCursor(Qt.PointingHandCursor)
        self.chip_this_month.mousePressEvent = lambda e: self._apply_chip("this_month")
        chips_layout.addWidget(self.chip_this_month)

        self.chip_needs = QLabel("Needs")
        self.chip_needs.setObjectName("filter-chip")
        self.chip_needs.setCursor(Qt.PointingHandCursor)
        self.chip_needs.mousePressEvent = lambda e: self._apply_chip("needs")
        chips_layout.addWidget(self.chip_needs)

        self.chip_wants = QLabel("Wants")
        self.chip_wants.setObjectName("filter-chip")
        self.chip_wants.setCursor(Qt.PointingHandCursor)
        self.chip_wants.mousePressEvent = lambda e: self._apply_chip("wants")
        chips_layout.addWidget(self.chip_wants)

        self.chip_over_cap = QLabel("Over Cap")
        self.chip_over_cap.setObjectName("filter-chip")
        self.chip_over_cap.setCursor(Qt.PointingHandCursor)
        self.chip_over_cap.mousePressEvent = lambda e: self._apply_chip("over_cap")
        chips_layout.addWidget(self.chip_over_cap)

        chips_layout.addStretch()
        actions_row.addLayout(chips_layout)

        filter_layout.addLayout(actions_row, 2, 0, 1, 8)

        layout.addWidget(filter_group)

        # Table view
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)
        layout.addWidget(self.table, stretch=1)

        # Summary row
        self.summary_lbl = QLabel()
        self.summary_lbl.setStyleSheet("font-size: 13px; color: #94a3b8; padding: 4px 0; background: transparent;")
        layout.addWidget(self.summary_lbl)

    def _apply_chip(self, chip_name):
        """Apply quick filter chip."""
        self.txt_search.clear()
        self.cmb_category.setCurrentText("All Categories")
        self.cmb_tag.setCurrentText("All Tags")
        self.dt_from.setDate(QDate.currentDate().addMonths(-1))
        self.dt_to.setDate(QDate.currentDate())
        self.spn_min.setValue(0)
        self.spn_max.setValue(999999999)

        if chip_name == "this_month":
            self.dt_from.setDate(QDate.currentDate().addDays(-30))
            self.dt_to.setDate(QDate.currentDate())
        elif chip_name == "needs":
            self.cmb_category.setCurrentText("rent")  # Will be populated from actual data
        elif chip_name == "wants":
            self.cmb_category.setCurrentText("dining_delivery")
        elif chip_name == "over_cap":
            pass  # Will be handled by envelope check

        self.apply_filters()

    def clear_filters(self):
        """Clear all filters."""
        self.txt_search.clear()
        self.cmb_category.setCurrentText("All Categories")
        self.cmb_tag.setCurrentText("All Tags")
        self.dt_from.setDate(QDate.currentDate().addMonths(-1))
        self.dt_to.setDate(QDate.currentDate())
        self.spn_min.setValue(0)
        self.spn_max.setValue(999999999)
        self.btn_clear_filters.setEnabled(False)
        self.filter_count_lbl.setText("0 filters active")
        self.apply_filters()

    def refresh(self):
        """Refresh data from ledger and repopulate filter combos."""
        self.model.set_transactions(self.ledger.transactions)

        # Populate category combo
        self.cmb_category.blockSignals(True)
        self.cmb_category.clear()
        self.cmb_category.addItem("All Categories")
        seen_cats = set()
        for t in self.ledger.transactions:
            cat = t.get("category", "")
            if cat and cat not in seen_cats:
                seen_cats.add(cat)
                self.cmb_category.addItem(cat)
        self.cmb_category.blockSignals(False)

        # Populate tag combo
        self.cmb_tag.blockSignals(True)
        self.cmb_tag.clear()
        self.cmb_tag.addItem("All Tags")
        seen_tags = set()
        for t in self.ledger.transactions:
            for tag in [x.strip() for x in (t.get("tags") or "").split(",") if x.strip()]:
                if tag not in seen_tags:
                    seen_tags.add(tag)
                    self.cmb_tag.addItem(tag)
        self.cmb_tag.blockSignals(False)

        self.apply_filters()

    def apply_filters(self):
        """Apply all filter criteria and refresh the table."""
        text = self.txt_search.text().strip() or None
        cat = self.cmb_category.currentText()
        cat = None if cat == "All Categories" else cat
        tag = self.cmb_tag.currentText()
        tag = None if tag == "All Tags" else tag

        date_from = self.dt_from.date().toPython() if self.dt_from.date().isValid() else None
        date_to = self.dt_to.date().toPython() if self.dt_to.date().isValid() else None

        min_amt = self.spn_min.value() if self.spn_min.value() > 0 else None
        max_amt = self.spn_max.value() if self.spn_max.value() < 999999999 else None

        self.model.filter_transactions(
            self.ledger.transactions,
            tag_filter=tag,
            category_filter=cat,
            date_from=date_from,
            date_to=date_to,
            min_amount=min_amt,
            max_amount=max_amt,
            text_search=text,
        )

        # Update summary
        total = sum(abs(float(t.get("amount", 0))) for t in self.model._filtered)
        count = len(self.model._filtered)
        self.summary_lbl.setText(f"{count} transaction(s) · Total: ₹{total:,.2f}")

        # Update filter count badge
        active_filters = 0
        if text: active_filters += 1
        if cat: active_filters += 1
        if tag: active_filters += 1
        if date_from: active_filters += 1
        if date_to: active_filters += 1
        if min_amt: active_filters += 1
        if max_amt: active_filters += 1

        self.filter_count_lbl.setText(f"{active_filters} filter(s) active")
        self.btn_clear_filters.setEnabled(active_filters > 0)

    def _show_context_menu(self, pos):
        index = self.table.indexAt(pos)
        if not index.isValid():
            return

        row = index.row()
        txn = self.model.get_transaction(row)
        if not txn:
            return

        menu = QMenu(self)

        copy_action = QAction("Copy as CSV Line", self)
        copy_action.triggered.connect(lambda: self._copy_txn(txn))
        menu.addAction(copy_action)

        menu.addSeparator()

        correct_action = QAction("Mark Correction (reverse sign)", self)
        correct_action.triggered.connect(lambda: self._mark_correction(txn))
        menu.addAction(correct_action)

        menu.exec(self.table.mapToGlobal(pos))

    def _copy_txn(self, txn):
        fields = [
            txn.get("id", ""), txn.get("date", ""), txn.get("type", ""),
            txn.get("category", ""), txn.get("bucket", ""), txn.get("amount", ""),
            txn.get("tags", ""), txn.get("note", ""), txn.get("device", ""),
            txn.get("created_at", ""),
        ]
        line = ",".join(f'"{f}"' if "," in f or '"' in f else f for f in fields)
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(line)

    def _mark_correction(self, txn):
        """Create a correction row (reverse sign) — for future entry."""
        from PySide6.QtWidgets import QInputDialog
        note, ok = QInputDialog.getText(
            self, "Correction Note",
            "Enter correction note:",
            text=f"correction for {txn.get('id', '')}"
        )
        if ok and note:
            from app.shared.helpers import fmt
            amt = abs(float(txn.get("amount", 0)))
            self.parent().statusBar().showMessage(
                f"Correction noted: {txn.get('category', '')} −{fmt(amt, '₹')} — {note}", 3000
            )

    def _on_add_txn(self):
        """Open PC entry form or navigate to add transaction."""
        self.parent().statusBar().showMessage(
            "Use the phone app or PC entry form to add transactions", 3000
        )
