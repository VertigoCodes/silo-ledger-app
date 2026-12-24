"""
Silo Ledger — Dashboard Tab
50/30/20 gauges, envelope caps, savings rate, key metrics.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QFrame,
    QProgressBar, QPushButton, QSizePolicy
)
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QColor

from app.pc.gui.models import LedgerData


class MetricCard(QFrame):
    """A single metric display card with tighter density."""

    def __init__(self, label: str, value: str, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)

        self.label_lbl = QLabel(label)
        self.label_lbl.setObjectName("metric-label")
        self.value_lbl = QLabel(value)
        self.value_lbl.setObjectName("metric-value")
        self.value_lbl.setProperty("tabular-nums", True)

        layout.addWidget(self.label_lbl)
        layout.addWidget(self.value_lbl)

    def set_value(self, value: str):
        self.value_lbl.setText(value)


class GaugeBar(QFrame):
    """A horizontal progress bar with label, percentage, and status."""

    def __init__(self, name: str, spent: float, cap: float, target_pct: float,
                 parent=None, bar_style: str = ""):
        super().__init__(parent)
        self.setObjectName("card")
        self.bar_style = bar_style
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        top = QHBoxLayout()
        self.name_lbl = QLabel(name)
        self.pct_lbl = QLabel()
        self.pct_lbl.setAlignment(Qt.AlignRight)
        top.addWidget(self.name_lbl)
        top.addWidget(self.pct_lbl)
        layout.addLayout(top)

        self.bar = QProgressBar()
        self.bar.setObjectName(bar_style)
        layout.addWidget(self.bar)

        self.detail_lbl = QLabel()
        self.detail_lbl.setObjectName("status-ok")
        layout.addWidget(self.detail_lbl)

        self.update_values(spent, cap, target_pct)

    def update_values(self, spent: float, cap: float, target_pct: float):
        pool = cap  # cap is the post-savings income for gauge purposes
        pct = (spent / pool * 100) if pool else 0

        self.bar.setRange(0, 100)
        self.bar.setValue(int(pct))

        status = "OK" if pct <= target_pct else "EXCEEDED"
        self.pct_lbl.setText(f"{pct:.1f}% (target ≤{target_pct}%)")

        detail = f"Spent: {spent:,.2f} / Target: {target_pct}% of pool"
        self.detail_lbl.setText(detail)

        if status == "EXCEEDED":
            self.detail_lbl.setObjectName("status-exceeded")
            self.bar.setObjectName("exceeded")
        else:
            self.detail_lbl.setObjectName("status-ok")
            self.bar.setObjectName(self.bar_style)

        self.detail_lbl.style().unpolish(self.detail_lbl)
        self.detail_lbl.style().polish(self.detail_lbl)
        self.bar.style().unpolish(self.bar)
        self.bar.style().polish(self.bar)


class DashboardTab(QWidget):
    """Main dashboard: 50/30/20 gauges, envelope caps, key metrics."""

    def __init__(self, ledger_data: LedgerData, parent=None):
        super().__init__(parent)
        self.ledger = ledger_data
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        # Title
        title = QLabel("Dashboard")
        title.setStyleSheet("font-size: 20px; font-weight: 700; color: #f1f5f9;")
        layout.addWidget(title)

        # Metric cards row - tighter density
        metrics_row = QHBoxLayout()
        metrics_row.setSpacing(8)
        self.card_income = MetricCard("Income", "₹0.00")
        self.card_savings = MetricCard("Savings Transferred", "₹0.00")
        self.card_pool = MetricCard("Post-Savings Pool", "₹0.00")
        self.card_spent = MetricCard("Total Expenses", "₹0.00")
        self.card_remaining = MetricCard("Remaining Pool", "₹0.00")
        for card in (self.card_income, self.card_savings, self.card_pool,
                     self.card_spent, self.card_remaining):
            metrics_row.addWidget(card)
        layout.addLayout(metrics_row)

        # 50/30/20 section
        gauge_section = QVBoxLayout()
        gauge_section.setSpacing(8)
        gauge_title = QLabel("50 / 30 / 20 Gauge")
        gauge_title.setStyleSheet("font-size: 16px; font-weight: 600; color: #cbd5e1;")
        gauge_section.addWidget(gauge_title)

        gauges_row = QHBoxLayout()
        gauges_row.setSpacing(8)
        self.gauge_needs = GaugeBar("Needs", 0, 1, 50, bar_style="needs")
        self.gauge_wants = GaugeBar("Wants", 0, 1, 30, bar_style="wants")
        self.gauge_savings = GaugeBar("Savings", 0, 1, 20, bar_style="savings")
        gauges_row.addWidget(self.gauge_needs)
        gauges_row.addWidget(self.gauge_wants)
        gauges_row.addWidget(self.gauge_savings)
        gauge_section.addLayout(gauges_row)
        layout.addLayout(gauge_section)

        # Envelope section
        env_section = QVBoxLayout()
        env_section.setSpacing(8)
        env_title = QLabel("Envelope Caps")
        env_title.setStyleSheet("font-size: 16px; font-weight: 600; color: #cbd5e1;")
        env_section.addWidget(env_title)

        self.env_grid = QGridLayout()
        self.env_grid.setHorizontalSpacing(12)
        self.env_grid.setVerticalSpacing(8)
        env_section.addLayout(self.env_grid)
        layout.addLayout(env_section)

        # Refresh button
        btn_row = QHBoxLayout()
        self.btn_refresh = QPushButton("Refresh Data")
        self.btn_refresh.setObjectName("btn-outline")
        self.btn_refresh.clicked.connect(self.refresh)
        btn_row.addWidget(self.btn_refresh)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        layout.addStretch()

    def refresh(self):
        stats = self.ledger.compute_month_stats()
        symbol = stats["symbol"]

        self.card_income.set_value(f"{symbol}{stats['income']:,.2f}")
        self.card_savings.set_value(f"{symbol}{stats['savings_done']:,.2f}")
        self.card_pool.set_value(f"{symbol}{stats['post_savings_income']:,.2f}")
        self.card_spent.set_value(f"{symbol}{stats['total_spent']:,.2f}")
        self.card_remaining.set_value(f"{symbol}{stats['remaining_pool']:,.2f}")

        pool = stats["post_savings_income"]
        self.gauge_needs.update_values(
            stats["bucket_spent"].get("needs", 0), pool, stats["needs_target_pct"]
        )
        self.gauge_wants.update_values(
            stats["bucket_spent"].get("wants", 0), pool, stats["wants_target_pct"]
        )
        self.gauge_savings.update_values(
            stats["savings_done"], pool, stats["savings_target_pct"]
        )

        # Clear existing envelope widgets
        while self.env_grid.count():
            child = self.env_grid.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        # Add envelope rows
        envelopes = stats["envelope_status"]
        for i, env in enumerate(envelopes):
            name_lbl = QLabel(env["name"])
            spent_lbl = QLabel(f"{symbol}{env['spent']:,.2f}")
            cap_lbl = QLabel(f"{symbol}{env['cap']:,.2f}")
            rem_lbl = QLabel(f"{symbol}{env['remaining']:,.2f}")
            status_lbl = QLabel(env["status"])
            status_lbl.setObjectName("status-ok" if env["status"] == "OK" else "status-exceeded")

            bar = QProgressBar()
            bar.setRange(0, 100)
            pct = (env["spent"] / env["cap"] * 100) if env["cap"] else 0
            bar.setValue(int(pct))
            bar.setObjectName("exceeded" if env["status"] == "EXCEEDED" else "")

            self.env_grid.addWidget(name_lbl, i, 0)
            self.env_grid.addWidget(spent_lbl, i, 1)
            self.env_grid.addWidget(cap_lbl, i, 2)
            self.env_grid.addWidget(rem_lbl, i, 3)
            self.env_grid.addWidget(status_lbl, i, 4)
            self.env_grid.addWidget(bar, i, 5)

        if not envelopes:
            no_env = QLabel("No envelope-capped categories configured.")
            no_env.setStyleSheet("color: #94a3b8; font-style: italic; background: transparent;")
            self.env_grid.addWidget(no_env, 0, 0, 1, 6)
