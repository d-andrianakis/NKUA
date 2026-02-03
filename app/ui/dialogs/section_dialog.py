"""Dialog for creating and editing sections."""

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QLabel,
    QLineEdit,
    QTextEdit,
    QDialogButtonBox,
)


class SectionDialog(QDialog):
    """Dialog for creating or editing a section."""

    def __init__(self, parent=None, title: str = "", notes: str = ""):
        """Initialize the section dialog.

        Args:
            parent: Parent widget.
            title: Initial title (for editing).
            notes: Initial notes (for editing).
        """
        super().__init__(parent)

        self._is_edit = bool(title)
        self._setup_ui(title, notes)

    def _setup_ui(self, title: str, notes: str):
        """Set up the dialog UI."""
        self.setWindowTitle("Edit Section" if self._is_edit else "Add Section")
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)

        # Title field
        title_label = QLabel("Title:")
        layout.addWidget(title_label)

        self._title_edit = QLineEdit()
        self._title_edit.setText(title)
        self._title_edit.setPlaceholderText("Enter section title...")
        layout.addWidget(self._title_edit)

        # Notes field
        notes_label = QLabel("Notes (optional):")
        layout.addWidget(notes_label)

        self._notes_edit = QTextEdit()
        self._notes_edit.setPlainText(notes or "")
        self._notes_edit.setPlaceholderText("Enter notes...")
        self._notes_edit.setMaximumHeight(100)
        layout.addWidget(self._notes_edit)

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
            Tuple of (title, notes).
        """
        return (
            self._title_edit.text().strip(),
            self._notes_edit.toPlainText().strip() or None
        )
