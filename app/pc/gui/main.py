"""
Silo Ledger — GUI Entry Point
Run from project root:

    python -m app.pc.gui.main
"""

import sys
import os
from pathlib import Path

from PySide6.QtWidgets import QApplication

from app.pc.gui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Silo Ledger")
    app.setOrganizationName("Silo Ledger")

    # Ensure we run from project root so relative paths work
    project_root = Path(__file__).resolve().parents[3]
    os.chdir(project_root)

    logo_path = "app/pc/gui/resources/logo.png"
    window = MainWindow(logo_path=logo_path if Path(logo_path).exists() else None)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
