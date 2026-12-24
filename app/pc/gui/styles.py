"""
Silo Ledger — GUI Styles (Dark Theme by Default)
QSS stylesheets for PySide6 application.
"""

DARK_THEME = """
QMainWindow {
    background-color: #0f172a;
    color: #f1f5f9;
    font-family: 'Segoe UI', 'Roboto', sans-serif;
}

QWidget {
    background-color: #0f172a;
    color: #f1f5f9;
    font-size: 13px;
}

QTabWidget::pane {
    border: 1px solid #334155;
    background-color: #0f172a;
}

QTabBar::tab {
    background-color: #1e293b;
    color: #94a3b8;
    padding: 8px 16px;
    margin-right: 2px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
}

QTabBar::tab:selected {
    background-color: #0f172a;
    color: #f1f5f9;
    border-bottom: 2px solid #3b82f6;
}

QTabBar::tab:hover:!selected {
    background-color: #1e293b;
    color: #cbd5e1;
}

QLabel {
    color: #f1f5f9;
    font-size: 13px;
    background: transparent;
}

QPushButton {
    background-color: #3b82f6;
    color: #ffffff;
    border: none;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 600;
    min-height: 32px;
}

QPushButton:hover {
    background-color: #2563eb;
}

QPushButton:pressed {
    background-color: #1d4ed8;
}

QPushButton:disabled {
    background-color: #475569;
    color: #94a3b8;
}

QPushButton#danger {
    background-color: #ef4444;
}

QPushButton#danger:hover {
    background-color: #dc2626;
}

QPushButton#success {
    background-color: #22c55e;
}

QPushButton#success:hover {
    background-color: #16a34a;
}

/* Compact theme toggle button */
QPushButton#btn-compact {
    background-color: transparent;
    color: #f1f5f9;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 6px 12px;
    font-weight: 600;
    min-height: 32px;
    min-width: 70px;
    max-width: 110px;
}

QPushButton#btn-compact:hover {
    background-color: #1e293b;
    border-color: #525252;
}

/* Outline button */
QPushButton#btn-outline {
    background-color: transparent;
    color: #f1f5f9;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 600;
    min-height: 32px;
}

QPushButton#btn-outline:hover {
    background-color: #1e293b;
    border-color: #525252;
}

QTableView {
    background-color: #1e293b;
    alternate-background-color: #0f172a;
    border: 1px solid #334155;
    gridline-color: #334155;
    selection-background-color: #3b82f6;
    selection-color: #ffffff;
    font-size: 12px;
}

QTableView::item {
    padding: 6px;
    border: none;
}

QHeaderView::section {
    background-color: #1e293b;
    color: #94a3b8;
    border: none;
    border-bottom: 1px solid #334155;
    padding: 8px;
    font-weight: 600;
}

QLineEdit, QDateEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #1e293b;
    color: #f1f5f9;
    border: 1px solid #334155;
    border-radius: 4px;
    padding: 6px;
    min-height: 36px;
}

QLineEdit:focus, QDateEdit:focus, QComboBox:focus {
    border: 1px solid #3b82f6;
}

QGroupBox {
    border: 1px solid #334155;
    border-radius: 6px;
    margin-top: 10px;
    padding-top: 8px;
    font-weight: 600;
    color: #cbd5e1;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 6px;
    color: #3b82f6;
}

QProgressBar {
    border: 1px solid #334155;
    border-radius: 4px;
    text-align: center;
    color: #f1f5f9;
    background-color: #1e293b;
    min-height: 20px;
}

QProgressBar::chunk {
    background-color: #3b82f6;
    border-radius: 3px;
}

QProgressBar#needs::chunk {
    background-color: #f59e0b;
}

QProgressBar#wants::chunk {
    background-color: #3b82f6;
}

QProgressBar#savings::chunk {
    background-color: #22c55e;
}

QProgressBar#exceeded::chunk {
    background-color: #ef4444;
}

QScrollBar:vertical {
    background-color: #0f172a;
    width: 12px;
    border: none;
}

QScrollBar::handle:vertical {
    background-color: #334155;
    min-height: 20px;
    border-radius: 6px;
}

QScrollBar::handle:vertical:hover {
    background-color: #475569;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

/* KPI metric cards - tighter density */
QLabel#metric-value {
    font-size: 22px;
    font-weight: 700;
    color: #f1f5f9;
    background: transparent;
    letter-spacing: -0.5px;
}

QLabel#metric-label {
    font-size: 11px;
    color: #94a3b8;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    background: transparent;
}

QLabel#status-ok {
    color: #22c55e;
    font-weight: 600;
    background: transparent;
}

QLabel#status-exceeded {
    color: #ef4444;
    font-weight: 600;
    background: transparent;
}

QFrame#card {
    background-color: #1e293b;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 10px;
    margin: 2px;
}

QTextEdit, QPlainTextEdit {
    background-color: #1e293b;
    color: #f1f5f9;
    border: 1px solid #334155;
    border-radius: 4px;
    padding: 8px;
}

/* Semantic pills for category/bucket/status */
QLabel.pill {
    padding: 2px 8px;
    border-radius: 12px;
    font-size: 10px;
    font-weight: 600;
    background: transparent;
    border: 1px solid;
}

QLabel.pill-wants {
    color: #f59e0b;
    border-color: #f59e0b;
    background: rgba(245, 158, 11, 0.1);
}

QLabel.pill-savings {
    color: #22c55e;
    border-color: #22c55e;
    background: rgba(34, 197, 94, 0.1);
}

QLabel.pill-needs {
    color: #3b82f6;
    border-color: #3b82f6;
    background: rgba(59, 130, 246, 0.1);
}

QLabel.pill-income {
    color: #22c55e;
    border-color: #22c55e;
    background: rgba(34, 197, 94, 0.1);
}

QLabel.pill-expense {
    color: #ef4444;
    border-color: #ef4444;
    background: rgba(239, 68, 68, 0.1);
}

/* Schema badge */
QLabel.schema-badge {
    padding: 2px 8px;
    border-radius: 12px;
    font-size: 10px;
    font-weight: 700;
    background: #1e293b;
    border: 1px solid #334155;
    color: #f1f5f9;
}

/* Copyable value */
QLabel.copyable {
    font-family: 'Segoe UI', 'Roboto', monospace;
    font-size: 11px;
    color: #3b82f6;
    background: transparent;
    cursor: pointer;
}

QLabel.copyable:hover {
    text-decoration: underline;
    color: #60a5fa;
}

/* Empty state */
QLabel.empty-state {
    font-size: 13px;
    color: #94a3b8;
    font-style: italic;
    background: transparent;
    padding: 20px;
    text-align: center;
}

/* Filter chips */
QLabel.filter-chip {
    padding: 4px 10px;
    border-radius: 16px;
    font-size: 11px;
    font-weight: 600;
    background: #1e293b;
    border: 1px solid #334155;
    color: #cbd5e1;
    cursor: pointer;
}

QLabel.filter-chip:hover {
    border-color: #3b82f6;
    color: #f1f5f9;
}

QLabel.filter-chip.active {
    background: #3b82f6;
    border-color: #3b82f6;
    color: #ffffff;
}
"""

LIGHT_THEME = """
QMainWindow {
    background-color: #f8fafc;
    color: #111827;
    font-family: 'Segoe UI', 'Roboto', sans-serif;
}

QWidget {
    background-color: #f8fafc;
    color: #111827;
    font-size: 13px;
}

QTabWidget::pane {
    border: 1px solid #e2e8f0;
    background-color: #f8fafc;
}

QTabBar::tab {
    background-color: #f1f5f9;
    color: #64748b;
    padding: 8px 16px;
    margin-right: 2px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
}

QTabBar::tab:selected {
    background-color: #f8fafc;
    color: #111827;
    border-bottom: 2px solid #2563eb;
}

QTabBar::tab:hover:!selected {
    background-color: #e2e8f0;
    color: #475569;
}

QLabel {
    color: #111827;
    font-size: 13px;
    background: transparent;
}

QPushButton {
    background-color: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 600;
    min-height: 32px;
}

QPushButton:hover {
    background-color: #1d4ed8;
}

QPushButton:pressed {
    background-color: #1e40af;
}

QPushButton:disabled {
    background-color: #cbd5e1;
    color: #94a3b8;
}

QPushButton#danger {
    background-color: #dc2626;
}

QPushButton#danger:hover {
    background-color: #b91c1c;
}

QPushButton#success {
    background-color: #16a34a;
}

QPushButton#success:hover {
    background-color: #15803d;
}

/* Compact theme toggle button */
QPushButton#btn-compact {
    background-color: transparent;
    color: #111827;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 6px 12px;
    font-weight: 600;
    min-height: 32px;
    min-width: 70px;
    max-width: 110px;
}

QPushButton#btn-compact:hover {
    background-color: #f1f5f9;
    border-color: #94a3b8;
}

/* Outline button */
QPushButton#btn-outline {
    background-color: transparent;
    color: #111827;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 600;
    min-height: 32px;
}

QPushButton#btn-outline:hover {
    background-color: #f1f5f9;
    border-color: #94a3b8;
}

QTableView {
    background-color: #ffffff;
    alternate-background-color: #f8fafc;
    border: 1px solid #e2e8f0;
    gridline-color: #e2e8f0;
    selection-background-color: #dbeafe;
    selection-color: #111827;
    font-size: 12px;
}

QTableView::item {
    padding: 6px;
    border: none;
}

QHeaderView::section {
    background-color: #f1f5f9;
    color: #475569;
    border: none;
    border-bottom: 1px solid #e2e8f0;
    padding: 8px;
    font-weight: 600;
}

QLineEdit, QDateEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #ffffff;
    color: #111827;
    border: 1px solid #cbd5e1;
    border-radius: 4px;
    padding: 6px;
    min-height: 36px;
}

QLineEdit:focus, QDateEdit:focus, QComboBox:focus {
    border: 1px solid #2563eb;
}

QGroupBox {
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    margin-top: 10px;
    padding-top: 8px;
    font-weight: 600;
    color: #475569;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 6px;
    color: #2563eb;
}

QProgressBar {
    border: 1px solid #e2e8f0;
    border-radius: 4px;
    text-align: center;
    color: #111827;
    background-color: #f1f5f9;
    min-height: 20px;
}

QProgressBar::chunk {
    background-color: #2563eb;
    border-radius: 3px;
}

QProgressBar#needs::chunk {
    background-color: #d97706;
}

QProgressBar#wants::chunk {
    background-color: #2563eb;
}

QProgressBar#savings::chunk {
    background-color: #16a34a;
}

QProgressBar#exceeded::chunk {
    background-color: #dc2626;
}

QScrollBar:vertical {
    background-color: #f8fafc;
    width: 12px;
    border: none;
}

QScrollBar::handle:vertical {
    background-color: #cbd5e1;
    min-height: 20px;
    border-radius: 6px;
}

QScrollBar::handle:vertical:hover {
    background-color: #94a3b8;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

/* KPI metric cards - tighter density */
QLabel#metric-value {
    font-size: 22px;
    font-weight: 700;
    color: #111827;
    background: transparent;
    letter-spacing: -0.5px;
}

QLabel#metric-label {
    font-size: 11px;
    color: #64748b;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    background: transparent;
}

QLabel#status-ok {
    color: #16a34a;
    font-weight: 600;
    background: transparent;
}

QLabel#status-exceeded {
    color: #dc2626;
    font-weight: 600;
    background: transparent;
}

QFrame#card {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 10px;
    margin: 2px;
}

QTextEdit, QPlainTextEdit {
    background-color: #ffffff;
    color: #111827;
    border: 1px solid #cbd5e1;
    border-radius: 4px;
    padding: 8px;
}

/* Semantic pills for category/bucket/status */
QLabel.pill {
    padding: 2px 8px;
    border-radius: 12px;
    font-size: 10px;
    font-weight: 600;
    background: transparent;
    border: 1px solid;
}

QLabel.pill-wants {
    color: #d97706;
    border-color: #d97706;
    background: rgba(217, 119, 6, 0.1);
}

QLabel.pill-savings {
    color: #16a34a;
    border-color: #16a34a;
    background: rgba(22, 163, 74, 0.1);
}

QLabel.pill-needs {
    color: #2563eb;
    border-color: #2563eb;
    background: rgba(37, 99, 235, 0.1);
}

QLabel.pill-income {
    color: #16a34a;
    border-color: #16a34a;
    background: rgba(22, 163, 74, 0.1);
}

QLabel.pill-expense {
    color: #dc2626;
    border-color: #dc2626;
    background: rgba(220, 38, 38, 0.1);
}

/* Schema badge */
QLabel.schema-badge {
    padding: 2px 8px;
    border-radius: 12px;
    font-size: 10px;
    font-weight: 700;
    background: #f1f5f9;
    border: 1px solid #e2e8f0;
    color: #111827;
}

/* Copyable value */
QLabel.copyable {
    font-family: 'Segoe UI', 'Roboto', monospace;
    font-size: 11px;
    color: #2563eb;
    background: transparent;
    cursor: pointer;
}

QLabel.copyable:hover {
    text-decoration: underline;
    color: #1d4ed8;
}

/* Empty state */
QLabel.empty-state {
    font-size: 13px;
    color: #64748b;
    font-style: italic;
    background: transparent;
    padding: 20px;
    text-align: center;
}

/* Filter chips */
QLabel.filter-chip {
    padding: 4px 10px;
    border-radius: 16px;
    font-size: 11px;
    font-weight: 600;
    background: #f1f5f9;
    border: 1px solid #e2e8f0;
    color: #475569;
    cursor: pointer;
}

QLabel.filter-chip:hover {
    border-color: #2563eb;
    color: #111827;
}

QLabel.filter-chip.active {
    background: #2563eb;
    border-color: #2563eb;
    color: #ffffff;
}
"""

def get_stylesheet(dark_mode: bool = True) -> str:
    return DARK_THEME if dark_mode else LIGHT_THEME
