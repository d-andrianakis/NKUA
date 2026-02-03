"""Main entry point for the Speech Recording & Transcription App."""

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from database import init_database
from core import get_settings
from ui import MainWindow


def setup_application() -> QApplication:
    """Set up and configure the Qt application.

    Returns:
        Configured QApplication instance.
    """
    # Enable high DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("Speech Recording & Transcription")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("NKUA")

    # Set default font
    font = QFont("Segoe UI", 10)
    app.setFont(font)

    return app


def setup_stylesheet(app: QApplication, theme: str = "light"):
    """Apply stylesheet to the application.

    Args:
        app: The QApplication instance.
        theme: Theme name ('light' or 'dark').
    """
    if theme == "dark":
        stylesheet = """
            QMainWindow, QDialog {
                background-color: #2b2b2b;
                color: #ffffff;
            }
            QWidget {
                background-color: #2b2b2b;
                color: #ffffff;
            }
            QGroupBox {
                border: 1px solid #555555;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QPushButton {
                background-color: #404040;
                border: 1px solid #555555;
                border-radius: 4px;
                padding: 8px 16px;
                color: #ffffff;
            }
            QPushButton:hover {
                background-color: #505050;
            }
            QPushButton:pressed {
                background-color: #606060;
            }
            QPushButton:disabled {
                background-color: #353535;
                color: #777777;
            }
            QLineEdit, QTextEdit, QComboBox {
                background-color: #353535;
                border: 1px solid #555555;
                border-radius: 4px;
                padding: 5px;
                color: #ffffff;
            }
            QTreeWidget, QListWidget {
                background-color: #353535;
                border: 1px solid #555555;
                border-radius: 4px;
                color: #ffffff;
            }
            QTreeWidget::item:selected, QListWidget::item:selected {
                background-color: #0078d4;
            }
            QToolBar {
                background-color: #353535;
                border: none;
                padding: 5px;
            }
            QStatusBar {
                background-color: #353535;
                color: #ffffff;
            }
            QMenuBar {
                background-color: #353535;
                color: #ffffff;
            }
            QMenu {
                background-color: #353535;
                color: #ffffff;
                border: 1px solid #555555;
            }
            QMenu::item:selected {
                background-color: #0078d4;
            }
        """
    else:
        stylesheet = """
            QMainWindow, QDialog {
                background-color: #f5f5f5;
            }
            QGroupBox {
                border: 1px solid #cccccc;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QPushButton {
                background-color: #ffffff;
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background-color: #e8e8e8;
            }
            QPushButton:pressed {
                background-color: #d0d0d0;
            }
            QPushButton:disabled {
                background-color: #f0f0f0;
                color: #999999;
            }
            QLineEdit, QTextEdit, QComboBox {
                background-color: #ffffff;
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 5px;
            }
            QTreeWidget, QListWidget {
                background-color: #ffffff;
                border: 1px solid #cccccc;
                border-radius: 4px;
            }
            QTreeWidget::item:selected, QListWidget::item:selected {
                background-color: #0078d4;
                color: #ffffff;
            }
            QToolBar {
                background-color: #ffffff;
                border-bottom: 1px solid #cccccc;
                padding: 5px;
            }
            QStatusBar {
                background-color: #f0f0f0;
                border-top: 1px solid #cccccc;
            }
        """

    app.setStyleSheet(stylesheet)


def main():
    """Main entry point."""
    # Initialize database
    app_dir = Path(__file__).parent
    db_path = str(app_dir / "app_data.db")
    init_database(db_path)

    # Create application
    app = setup_application()

    # Get theme from settings
    settings = get_settings()
    theme = settings.theme

    # Apply stylesheet
    setup_stylesheet(app, theme)

    # Ensure recordings folder exists
    recordings_folder = settings.recordings_folder
    recordings_folder.mkdir(parents=True, exist_ok=True)

    # Create and show main window
    window = MainWindow()
    window.show()

    # Run application
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
