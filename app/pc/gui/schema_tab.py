"""
Silo Ledger — Schema Tab
Read-only overview of categories, tags, and config.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableView, QGroupBox,
    QHeaderView, QFrame
)
from PySide6.QtCore import Qt

from app.pc.gui.models import CategoryTableModel, TagTableModel


class SchemaTab(QWidget):
    """Read-only schema overview: categories, tags, config."""

    def __init__(self, ledger_data, parent=None):
        super().__init__(parent)
        self.ledger = ledger_data
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        title = QLabel("Schema Overview")
        title.setStyleSheet("font-size: 24px; font-weight: 700; color: #f1f5f9;")
        layout.addWidget(title)

        # Config group
        config_group = QGroupBox("Global Config")
        config_layout = QVBoxLayout(config_group)
        self.config_labels = {}
        config_fields = [
            ("schema_version", "Schema Version"),
            ("currency", "Currency"),
            ("currency_symbol", "Currency Symbol"),
            ("default_savings_percent", "Default Savings %"),
            ("needs_target_pct", "Needs Target %"),
            ("wants_target_pct", "Wants Target %"),
            ("savings_target_pct", "Savings Target %"),
            ("month_start_day", "Month Start Day"),
            ("timezone", "Timezone"),
        ]
        for key, label_text in config_fields:
            row = QHBoxLayout()
            lbl = QLabel(label_text)
            val = QLabel("—")
            val.setStyleSheet("font-weight: 600; color: #3b82f6;")
            row.addWidget(lbl)
            row.addStretch()
            row.addWidget(val)
            config_layout.addLayout(row)
            self.config_labels[key] = val
        layout.addWidget(config_group)

        # Categories table
        cat_group = QGroupBox("Categories")
        cat_layout = QVBoxLayout(cat_group)
        self.cat_table = QTableView()
        self.cat_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        cat_layout.addWidget(self.cat_table)
        layout.addWidget(cat_group)

        # Tags table
        tags_group = QGroupBox("Tags")
        tags_layout = QVBoxLayout(tags_group)
        self.tags_table = QTableView()
        self.tags_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        tags_layout.addWidget(self.tags_table)
        layout.addWidget(tags_group)

        layout.addStretch()

    def refresh(self):
        config = self.ledger.config
        for key, val_lbl in self.config_labels.items():
            value = config.get(key, "—")
            val_lbl.setText(str(value))

        self.cat_table.setModel(
            CategoryTableModel(self.ledger.categories)
        )
        self.tags_table.setModel(
            TagTableModel(self.ledger.tags)
        )
