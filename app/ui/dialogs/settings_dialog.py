"""Dialog for application settings."""

from pathlib import Path

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QComboBox,
    QCheckBox,
    QPushButton,
    QDialogButtonBox,
    QGroupBox,
    QFileDialog,
    QSpinBox,
)
from PySide6.QtCore import Qt

from core import get_settings, SettingsKeys
from services import get_recording_service


class SettingsDialog(QDialog):
    """Dialog for configuring application settings."""

    def __init__(self, parent=None):
        """Initialize the settings dialog.

        Args:
            parent: Parent widget.
        """
        super().__init__(parent)

        self._settings = get_settings()
        self._recording_service = get_recording_service()
        self._setup_ui()
        self._load_settings()

    def _setup_ui(self):
        """Set up the dialog UI."""
        self.setWindowTitle("Settings")
        self.setMinimumWidth(500)

        layout = QVBoxLayout(self)

        # Recording Settings Group
        recording_group = QGroupBox("Recording")
        recording_layout = QVBoxLayout(recording_group)

        # Recordings folder
        folder_layout = QHBoxLayout()
        folder_layout.addWidget(QLabel("Recordings Folder:"))
        self._folder_edit = QLineEdit()
        self._folder_edit.setReadOnly(True)
        folder_layout.addWidget(self._folder_edit)
        self._btn_browse = QPushButton("Browse...")
        self._btn_browse.clicked.connect(self._browse_folder)
        folder_layout.addWidget(self._btn_browse)
        recording_layout.addLayout(folder_layout)

        # Sample rate
        sample_layout = QHBoxLayout()
        sample_layout.addWidget(QLabel("Sample Rate:"))
        self._sample_combo = QComboBox()
        self._sample_combo.addItem("22050 Hz", "22050")
        self._sample_combo.addItem("44100 Hz", "44100")
        self._sample_combo.addItem("48000 Hz", "48000")
        sample_layout.addWidget(self._sample_combo)
        sample_layout.addStretch()
        recording_layout.addLayout(sample_layout)

        # Audio format
        format_layout = QHBoxLayout()
        format_layout.addWidget(QLabel("Audio Format:"))
        self._format_combo = QComboBox()
        self._format_combo.addItem("WAV", "wav")
        format_layout.addWidget(self._format_combo)
        format_layout.addStretch()
        recording_layout.addLayout(format_layout)

        # Microphone
        mic_layout = QHBoxLayout()
        mic_layout.addWidget(QLabel("Microphone:"))
        self._mic_combo = QComboBox()
        self._mic_combo.setMinimumWidth(200)
        mic_layout.addWidget(self._mic_combo)
        mic_layout.addStretch()
        recording_layout.addLayout(mic_layout)

        layout.addWidget(recording_group)

        # Transcription Settings Group
        transcription_group = QGroupBox("Transcription")
        transcription_layout = QVBoxLayout(transcription_group)

        # Language
        lang_layout = QHBoxLayout()
        lang_layout.addWidget(QLabel("Default Language:"))
        self._lang_combo = QComboBox()
        for code, name in self._settings.SUPPORTED_LANGUAGES.items():
            self._lang_combo.addItem(name, code)
        lang_layout.addWidget(self._lang_combo)
        lang_layout.addStretch()
        transcription_layout.addLayout(lang_layout)

        # Auto-transcribe
        self._auto_transcribe_check = QCheckBox("Automatically transcribe after recording")
        transcription_layout.addWidget(self._auto_transcribe_check)

        layout.addWidget(transcription_group)

        # Appearance Settings Group
        appearance_group = QGroupBox("Appearance")
        appearance_layout = QVBoxLayout(appearance_group)

        # Theme
        theme_layout = QHBoxLayout()
        theme_layout.addWidget(QLabel("Theme:"))
        self._theme_combo = QComboBox()
        self._theme_combo.addItem("Light", "light")
        self._theme_combo.addItem("Dark", "dark")
        theme_layout.addWidget(self._theme_combo)
        theme_layout.addStretch()
        appearance_layout.addLayout(theme_layout)

        layout.addWidget(appearance_group)

        # Stretch
        layout.addStretch()

        # Buttons
        button_layout = QHBoxLayout()

        self._btn_save = QPushButton("Save")
        self._btn_save.clicked.connect(self._on_save_clicked)
        button_layout.addWidget(self._btn_save)

        button_layout.addStretch()

        button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        button_box.accepted.connect(self._save_and_accept)
        button_box.rejected.connect(self.reject)
        button_layout.addWidget(button_box)

        layout.addLayout(button_layout)

    def _load_settings(self):
        """Load current settings into the UI."""
        # Recordings folder
        self._folder_edit.setText(str(self._settings.recordings_folder))

        # Microphone
        self._mic_combo.clear()
        self._mic_combo.addItem("Default", "")
        devices = self._recording_service.get_input_devices()
        for device in devices:
            self._mic_combo.addItem(device["name"], str(device["index"]))
        current_device = self._settings.microphone_device
        if current_device:
            index = self._mic_combo.findData(current_device)
            if index >= 0:
                self._mic_combo.setCurrentIndex(index)

        # Sample rate
        sample_rate = str(self._settings.sample_rate)
        index = self._sample_combo.findData(sample_rate)
        if index >= 0:
            self._sample_combo.setCurrentIndex(index)

        # Audio format
        audio_format = self._settings.audio_format
        index = self._format_combo.findData(audio_format)
        if index >= 0:
            self._format_combo.setCurrentIndex(index)

        # Language
        language = self._settings.transcription_language
        index = self._lang_combo.findData(language)
        if index >= 0:
            self._lang_combo.setCurrentIndex(index)

        # Auto-transcribe
        self._auto_transcribe_check.setChecked(self._settings.auto_transcribe)

        # Theme
        theme = self._settings.theme
        index = self._theme_combo.findData(theme)
        if index >= 0:
            self._theme_combo.setCurrentIndex(index)

    def _browse_folder(self):
        """Open folder browser dialog."""
        folder = QFileDialog.getExistingDirectory(
            self,
            "Select Recordings Folder",
            str(self._settings.recordings_folder)
        )
        if folder:
            self._folder_edit.setText(folder)

    def _save_settings(self):
        """Save all settings."""
        self._settings.recordings_folder = Path(self._folder_edit.text())
        self._settings.sample_rate = int(self._sample_combo.currentData())
        self._settings.audio_format = self._format_combo.currentData()
        self._settings.microphone_device = self._mic_combo.currentData() or ""
        self._settings.transcription_language = self._lang_combo.currentData()
        self._settings.auto_transcribe = self._auto_transcribe_check.isChecked()
        self._settings.theme = self._theme_combo.currentData()

    def _on_save_clicked(self):
        """Handle save button click."""
        self._save_settings()
        self._btn_save.setText("Saved!")
        # Reset button text after a short delay
        from PySide6.QtCore import QTimer
        QTimer.singleShot(1500, lambda: self._btn_save.setText("Save"))

    def _save_and_accept(self):
        """Save settings and close dialog."""
        self._save_settings()
        self.accept()
