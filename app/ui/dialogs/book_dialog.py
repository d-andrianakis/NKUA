"""Dialog for creating and editing books."""

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTextEdit,
    QPushButton,
    QDialogButtonBox,
)
from PySide6.QtCore import Qt


class BookDialog(QDialog):
    """Dialog for creating or editing a book."""

    def __init__(self, parent=None, title: str = "", description: str = ""):
        """Initialize the book dialog.

        Args:
            parent: Parent widget.
            title: Initial title (for editing).
            description: Initial description (for editing).
        """
        super().__init__(parent)

        self._is_edit = bool(title)
        self._setup_ui(title, description)

    def _setup_ui(self, title: str, description: str):
        """Set up the dialog UI."""
        self.setWindowTitle("Edit Book" if self._is_edit else "Add Book")
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)

        # Title field
        title_label = QLabel("Title:")
        layout.addWidget(title_label)

        self._title_edit = QLineEdit()
        self._title_edit.setText(title)
        self._title_edit.setPlaceholderText("Enter book title...")
        layout.addWidget(self._title_edit)

        # Description field
        desc_label = QLabel("Description (optional):")
        layout.addWidget(desc_label)

        self._desc_edit = QTextEdit()
        self._desc_edit.setPlainText(description or "")
        self._desc_edit.setPlaceholderText("Enter book description...")
        self._desc_edit.setMaximumHeight(100)
        layout.addWidget(self._desc_edit)

        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        button_box.accepted.connect(self._validate_and_accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def _validate_and_accept(self):
        """Validate input and accept dialog."""
        if not self._title_edit.text().strip():
            self._title_edit.setFocus()
            return

        self.accept()

    def get_values(self) -> tuple[str, str]:
        """Get the entered values.

        Returns:
            Tuple of (title, description).
        """
        return (
            self._title_edit.text().strip(),
            self._desc_edit.toPlainText().strip() or None
        )
