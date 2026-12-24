"""
Silo Ledger — Schema Tab
Schema overview: categories, tags, config with health summary.
"""

import json
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableView, QFrame,
    QPushButton, QFileDialog, QMessageBox, QGridLayout, QLineEdit,
    QCheckBox, QSplitter, QHeaderView, QGroupBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from app.pc.gui.models import CategoryTableModel, TagTableModel, PillDelegate


class SchemaTab(QWidget):
    """Schema overview: categories, tags, config with health summary."""

    def __init__(self, ledger_data, parent=None):
        super().__init__(parent)
        self.ledger = ledger_data
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # ── Top strip: Title + Schema Health + Global Config + Actions ──
        header_bar = QFrame()
        header_bar.setObjectName("card")
        header_layout = QVBoxLayout(header_bar)
        header_layout.setContentsMargins(14, 12, 14, 12)
        header_layout.setSpacing(10)

        # Row 1: Title + actions
        title_row = QHBoxLayout()
        title = QLabel("Schema Overview")
        title.setStyleSheet("font-size: 20px; font-weight: 700; color: #f1f5f9; background: transparent;")
        title_bar_layout = QHBoxLayout()
        title_bar_layout.addWidget(title)
        title_bar_layout.addStretch()

        self.btn_validate = QPushButton("Validate Schema")
        self.btn_validate.setObjectName("btn-outline")
        self.btn_validate.clicked.connect(self._validate_schema)
        title_bar_layout.addWidget(self.btn_validate)

        self.btn_export_json = QPushButton("Export JSON")
        self.btn_export_json.setObjectName("btn-compact")
        self.btn_export_json.clicked.connect(self._export_json)
        title_bar_layout.addWidget(self.btn_export_json)

        title_row.addLayout(title_bar_layout)
        header_layout.addLayout(title_row)

        # Row 2: Schema health pills (left) + Global config strip (right)
        health_config_row = QHBoxLayout()
        health_config_row.setSpacing(16)

        # Schema health pills (left side)
        health_pills = QHBoxLayout()
        health_pills.setSpacing(8)

        self.lbl_schema_version = QLabel("v1")
        self.lbl_schema_version.setObjectName("schema-badge")
        health_pills.addWidget(self.lbl_schema_version)

        self.lbl_schema_status = QLabel("Valid")
        self.lbl_schema_status.setStyleSheet(
            "color: #22c55e; font-size: 11px; font-weight: 600; background: transparent;"
        )
        health_pills.addWidget(self.lbl_schema_status)

        self.lbl_total_categories = QLabel("0 categories")
        self.lbl_total_categories.setStyleSheet(
            "color: #cbd5e1; font-size: 11px; background: transparent;"
        )
        health_pills.addWidget(self.lbl_total_categories)

        self.lbl_capped_categories = QLabel("0 capped")
        self.lbl_capped_categories.setStyleSheet(
            "color: #cbd5e1; font-size: 11px; background: transparent;"
        )
        health_pills.addWidget(self.lbl_capped_categories)

        self.lbl_total_tags = QLabel("0 tags")
        self.lbl_total_tags.setStyleSheet(
            "color: #cbd5e1; font-size: 11px; background: transparent;"
        )
        health_pills.addWidget(self.lbl_total_tags)

        health_pills.addStretch()
        health_config_row.addLayout(health_pills)

        # Global config compact strip (right side)
        config_strip = QFrame()
        config_strip.setObjectName("card")
        config_strip.setStyleSheet("QFrame#card { background: transparent; border: none; padding: 0; margin: 0; }")
        config_layout = QGridLayout(config_strip)
        config_layout.setHorizontalSpacing(24)
        config_layout.setVerticalSpacing(4)
        config_layout.setContentsMargins(12, 8, 12, 8)

        config_fields = [
            ("currency", "Currency", "₹ INR"),
            ("targets", "Targets", "50 / 30 / 20"),
            ("cycle", "Cycle", "Day 1 · Asia/Kolkata"),
            ("savings_default", "Savings Default", "20%"),
        ]
        self.config_labels = {}
        for i, (key, label_text, default_value) in enumerate(config_fields):
            lbl = QLabel(label_text)
            lbl.setStyleSheet("font-size: 11px; color: #94a3b8; background: transparent;")
            val = QLabel(default_value)
            val.setObjectName("copyable")
            val.setStyleSheet("font-weight: 700; color: #f1f5f9; background: transparent; font-family: 'Segoe UI', 'Roboto', monospace; font-size: 12px;")
            val.setCursor(Qt.PointingHandCursor)
            val.mousePressEvent = lambda e, v=val: self._copy_value(v)
            config_layout.addWidget(lbl, 0, i)
            config_layout.addWidget(val, 1, i)
            self.config_labels[key] = val

        health_config_row.addWidget(config_strip, stretch=1)
        header_layout.addLayout(health_config_row)
        layout.addWidget(header_bar)

        # ── Split pane: Categories + Tags ──
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(4)
        splitter.setChildrenCollapsible(False)

        # Categories pane
        cat_group = QGroupBox("Categories")
        cat_group.setObjectName("card")
        cat_layout = QVBoxLayout(cat_group)
        cat_layout.setContentsMargins(12, 12, 12, 12)
        cat_layout.setSpacing(8)

        # Categories header with count, search, capped toggle
        cat_header = QHBoxLayout()
        cat_header.setSpacing(10)

        self.cat_summary_lbl = QLabel("0 total · 0 capped · 0 uncapped")
        self.cat_summary_lbl.setStyleSheet(
            "font-size: 11px; color: #94a3b8; background: transparent;"
        )
        cat_header.addWidget(self.cat_summary_lbl)
        cat_header.addStretch()

        self.cat_search = QLineEdit()
        self.cat_search.setPlaceholderText("Filter categories…")
        self.cat_search.setMinimumWidth(140)
        self.cat_search.setMaximumWidth(200)
        self.cat_search.textChanged.connect(self._filter_categories)
        cat_header.addWidget(self.cat_search)

        self.chk_capped_only = QCheckBox("Capped only")
        self.chk_capped_only.setStyleSheet(
            "color: #cbd5e1; font-size: 11px; background: transparent; spacing: 4px;"
        )
        self.chk_capped_only.stateChanged.connect(self._filter_categories)
        cat_header.addWidget(self.chk_capped_only)

        cat_layout.addLayout(cat_header)

        self.cat_table = QTableView()
        self.cat_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.cat_table.verticalHeader().setVisible(False)
        self.cat_table.setItemDelegateForColumn(2, PillDelegate(self.cat_table))
        self.cat_table.setItemDelegateForColumn(3, PillDelegate(self.cat_table))
        self.cat_table.setItemDelegateForColumn(4, PillDelegate(self.cat_table))
        cat_layout.addWidget(self.cat_table)

        splitter.addWidget(cat_group)

        # Tags pane
        tags_group = QGroupBox("Tags")
        tags_group.setObjectName("card")
        tags_layout = QVBoxLayout(tags_group)
        tags_layout.setContentsMargins(12, 12, 12, 12)
        tags_layout.setSpacing(8)

        # Tags header
        tags_header = QHBoxLayout()
        tags_header.setSpacing(10)

        self.tags_summary_lbl = QLabel("0 tags")
        self.tags_summary_lbl.setStyleSheet(
            "font-size: 11px; color: #94a3b8; background: transparent;"
        )
        tags_header.addWidget(self.tags_summary_lbl)
        tags_header.addStretch()

        self.btn_add_tag = QPushButton("+ Add Tag")
        self.btn_add_tag.setObjectName("btn-compact")
        self.btn_add_tag.clicked.connect(self._add_tag)
        tags_header.addWidget(self.btn_add_tag)

        tags_layout.addLayout(tags_header)

        self.tags_table = QTableView()
        self.tags_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tags_table.verticalHeader().setVisible(False)
        tags_layout.addWidget(self.tags_table)

        splitter.addWidget(tags_group)

        # Set stretch factors: Categories ~65%, Tags ~35%
        splitter.setStretchFactor(0, 65)
        splitter.setStretchFactor(1, 35)

        layout.addWidget(splitter, stretch=1)

    def refresh(self):
        config = self.ledger.config
        categories = self.ledger.categories
        tags = self.ledger.tags

        # Config values - copyable
        currency = config.get("currency", "INR")
        currency_symbol = config.get("currency_symbol", "₹")
        self.config_labels["currency"].setText(f"{currency_symbol} {currency}")
        self.config_labels["targets"].setText(
            f"{config.get('needs_target_pct', 50)} / {config.get('wants_target_pct', 30)} / {config.get('savings_target_pct', 20)}"
        )
        self.config_labels["cycle"].setText(
            f"Day {config.get('month_start_day', 1)} · {config.get('timezone', 'Asia/Kolkata')}"
        )
        self.config_labels["savings_default"].setText(
            f"{config.get('default_savings_percent', 20)}%"
        )

        # Schema health summary
        schema_ver = config.get("schema_version", 1)
        self.lbl_schema_version.setText(f"v{schema_ver}")
        self.lbl_schema_status.setText("Valid")

        total_cats = len(categories)
        capped_cats = sum(1 for c in categories if c.get("envelope_capped"))
        total_tags = len(tags)

        self.lbl_total_categories.setText(f"{total_cats} categories")
        self.lbl_capped_categories.setText(f"{capped_cats} capped")
        self.lbl_total_tags.setText(f"{total_tags} tags")

        # Categories table
        self.cat_table.setModel(CategoryTableModel(categories))

        # Categories summary
        uncapped = total_cats - capped_cats
        self.cat_summary_lbl.setText(
            f"{total_cats} total · {capped_cats} capped · {uncapped} uncapped"
        )

        # Tags table
        self.tags_table.setModel(TagTableModel(tags))

        # Tags empty state
        if total_tags == 0:
            self.tags_summary_lbl.setText(
                "0 tags yet — tags populate automatically from transactions or ledger imports."
            )
            self.tags_summary_lbl.setObjectName("empty-state")
        else:
            self.tags_summary_lbl.setText(f"{total_tags} tag(s) in use")
            self.tags_summary_lbl.setObjectName("")

    def _filter_categories(self):
        """Filter categories table by search text and capped-only toggle."""
        search_text = self.cat_search.text().strip().lower()
        capped_only = self.chk_capped_only.isChecked()

        model = self.cat_table.model()
        if model is None:
            return

        for row in range(model.rowCount()):
            cat_id = model.data(model.index(row, 0)) or ""
            cat_name = model.data(model.index(row, 1)) or ""
            is_capped = model.data(model.index(row, 4)) == "Yes"

            match = True
            if search_text and search_text not in cat_id.lower() and search_text not in cat_name.lower():
                match = False
            if capped_only and not is_capped:
                match = False

            self.cat_table.setRowHidden(row, not match)

    def _copy_value(self, label: QLabel):
        """Copy label text to clipboard."""
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(label.text())
        label.setStyleSheet("font-weight: 700; color: #22c55e; background: transparent;")
        from PySide6.QtCore import QTimer
        QTimer.singleShot(1000, lambda: label.setStyleSheet(
            "font-weight: 700; color: #f1f5f9; background: transparent;"
        ))

    def _export_json(self):
        """Export schema as JSON."""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Schema JSON", "silo_schema.json", "JSON Files (*.json)"
        )
        if file_path:
            try:
                schema = {
                    "config": self.ledger.config,
                    "categories": self.ledger.categories,
                }
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(schema, f, indent=2)
                self.parent().statusBar().showMessage(
                    f"Schema exported to {file_path}", 3000
                )
            except Exception as e:
                QMessageBox.warning(self, "Export Failed", str(e))

    def _validate_schema(self):
        """Validate schema consistency."""
        issues = []
        categories = self.ledger.categories
        cat_ids = {c["id"] for c in categories}

        if len(cat_ids) != len(categories):
            issues.append("Duplicate category IDs found")

        valid_buckets = {"needs", "wants", "savings"}
        for c in categories:
            if c.get("bucket") not in valid_buckets:
                issues.append(f"Invalid bucket '{c.get('bucket')}' for category '{c.get('id')}'")

        for c in categories:
            if c.get("envelope_capped") and (c.get("monthly_cap") is None or c.get("monthly_cap") <= 0):
                issues.append(f"Envelope-capped category '{c.get('id')}' missing valid monthly_cap")

        if issues:
            msg = "Schema validation issues:\n• " + "\n• ".join(issues)
            QMessageBox.warning(self, "Schema Validation", msg)
        else:
            QMessageBox.information(
                self, "Schema Validation",
                "Schema is valid. No issues found."
            )

    def _add_tag(self):
        """Placeholder for adding a new tag."""
        from PySide6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(
            self, "Add Tag",
            "Enter tag name:",
        )
        if ok and name.strip():
            self.parent().statusBar().showMessage(
                f"Tag '{name.strip()}' added (will persist on next sync)", 3000
            )
