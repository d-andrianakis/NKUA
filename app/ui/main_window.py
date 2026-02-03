"""Main window for the Speech Recording & Transcription App."""

from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QSplitter,
    QTreeWidget,
    QTreeWidgetItem,
    QListWidget,
    QListWidgetItem,
    QTextEdit,
    QPushButton,
    QLabel,
    QToolBar,
    QStatusBar,
    QMenu,
    QMessageBox,
    QInputDialog,
    QComboBox,
    QGroupBox,
    QFrame,
    QProgressBar,
)
from PySide6.QtCore import Qt, QTimer, Signal, Slot, QUrl
from PySide6.QtGui import QAction, QIcon, QFont
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput

from database import get_database, Book, Section, Recording
from services import (
    get_recording_service,
    get_file_service,
    get_transcription_service,
    RecordingState,
)
from core import get_settings

from .dialogs.book_dialog import BookDialog
from .dialogs.section_dialog import SectionDialog
from .dialogs.settings_dialog import SettingsDialog


class MainWindow(QMainWindow):
    """Main application window."""

    # Signals
    recording_started = Signal()
    recording_stopped = Signal(str)  # file_path
    transcription_progress = Signal(int, str)  # recording_id, status
    transcription_complete = Signal(int, str)  # recording_id, transcript
    transcription_error = Signal(int, str)  # recording_id, error

    def __init__(self):
        """Initialize the main window."""
        super().__init__()

        self._db = get_database()
        self._settings = get_settings()
        self._recording_service = get_recording_service()
        self._file_service = get_file_service()
        self._transcription_service = get_transcription_service()

        # Current selection
        self._current_book: Book = None
        self._current_section: Section = None
        self._current_recording: Recording = None

        # Media player
        self._media_player = QMediaPlayer()
        self._audio_output = QAudioOutput()
        self._media_player.setAudioOutput(self._audio_output)

        # Timer for recording duration
        self._duration_timer = QTimer()
        self._duration_timer.timeout.connect(self._update_recording_duration)

        # Setup UI
        self._setup_ui()
        self._setup_toolbar()
        self._setup_statusbar()
        self._setup_callbacks()

        # Load initial data
        self._refresh_books()

    def _setup_ui(self):
        """Set up the main UI layout."""
        self.setWindowTitle("Speech Recording & Transcription")
        self.setMinimumSize(1000, 700)

        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Main layout
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)

        # Create splitter for resizable panels
        splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(splitter)

        # Left panel - Book/Section tree
        left_panel = self._create_left_panel()
        splitter.addWidget(left_panel)

        # Middle panel - Recordings list
        middle_panel = self._create_middle_panel()
        splitter.addWidget(middle_panel)

        # Right panel - Recording details and controls
        right_panel = self._create_right_panel()
        splitter.addWidget(right_panel)

        # Set splitter sizes
        splitter.setSizes([250, 300, 450])

    def _create_left_panel(self) -> QWidget:
        """Create the left panel with book/section tree."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)

        # Header
        header = QLabel("Books & Sections")
        header.setStyleSheet("font-weight: bold; font-size: 14px; padding: 5px;")
        layout.addWidget(header)

        # Tree widget
        self._tree_widget = QTreeWidget()
        self._tree_widget.setHeaderHidden(True)
        self._tree_widget.itemClicked.connect(self._on_tree_item_clicked)
        self._tree_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        self._tree_widget.customContextMenuRequested.connect(self._show_tree_context_menu)
        layout.addWidget(self._tree_widget)

        # Buttons
        btn_layout = QHBoxLayout()
        self._btn_add_book = QPushButton("+ Book")
        self._btn_add_book.clicked.connect(self._add_book)
        btn_layout.addWidget(self._btn_add_book)

        self._btn_add_section = QPushButton("+ Section")
        self._btn_add_section.clicked.connect(self._add_section)
        self._btn_add_section.setEnabled(False)
        btn_layout.addWidget(self._btn_add_section)

        layout.addLayout(btn_layout)

        return panel

    def _create_middle_panel(self) -> QWidget:
        """Create the middle panel with recordings list."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)

        # Header
        self._recordings_header = QLabel("Recordings")
        self._recordings_header.setStyleSheet("font-weight: bold; font-size: 14px; padding: 5px;")
        layout.addWidget(self._recordings_header)

        # List widget
        self._recordings_list = QListWidget()
        self._recordings_list.itemClicked.connect(self._on_recording_clicked)
        self._recordings_list.itemDoubleClicked.connect(self._play_selected_recording)
        self._recordings_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self._recordings_list.customContextMenuRequested.connect(self._show_recordings_context_menu)
        layout.addWidget(self._recordings_list)

        return panel

    def _create_right_panel(self) -> QWidget:
        """Create the right panel with recording controls."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)

        # Recording Controls Group
        recording_group = QGroupBox("Recording")
        recording_layout = QVBoxLayout(recording_group)

        # Recording status
        self._lbl_recording_status = QLabel("Ready")
        self._lbl_recording_status.setStyleSheet("font-size: 16px; font-weight: bold;")
        self._lbl_recording_status.setAlignment(Qt.AlignCenter)
        recording_layout.addWidget(self._lbl_recording_status)

        # Recording duration
        self._lbl_duration = QLabel("00:00")
        self._lbl_duration.setStyleSheet("font-size: 24px; font-family: monospace;")
        self._lbl_duration.setAlignment(Qt.AlignCenter)
        recording_layout.addWidget(self._lbl_duration)

        # Recording buttons
        btn_layout = QHBoxLayout()

        self._btn_record = QPushButton("Record")
        self._btn_record.setStyleSheet("QPushButton { background-color: #d98880; color: white; padding: 10px; } QPushButton:hover { background-color: #e74c3c; }")
        self._btn_record.clicked.connect(self._toggle_recording)
        self._btn_record.setEnabled(False)
        btn_layout.addWidget(self._btn_record)

        self._btn_pause = QPushButton("Pause")
        self._btn_pause.clicked.connect(self._pause_recording)
        self._btn_pause.setEnabled(False)
        btn_layout.addWidget(self._btn_pause)

        self._btn_stop = QPushButton("Stop")
        self._btn_stop.clicked.connect(self._stop_recording)
        self._btn_stop.setEnabled(False)
        btn_layout.addWidget(self._btn_stop)

        recording_layout.addLayout(btn_layout)
        layout.addWidget(recording_group)

        # Playback Controls Group
        playback_group = QGroupBox("Playback")
        playback_layout = QVBoxLayout(playback_group)

        # Playback buttons
        playback_btn_layout = QHBoxLayout()

        self._btn_play = QPushButton("Play")
        self._btn_play.clicked.connect(self._play_selected_recording)
        self._btn_play.setEnabled(False)
        playback_btn_layout.addWidget(self._btn_play)

        self._btn_stop_playback = QPushButton("Stop")
        self._btn_stop_playback.clicked.connect(self._stop_playback)
        self._btn_stop_playback.setEnabled(False)
        playback_btn_layout.addWidget(self._btn_stop_playback)

        playback_layout.addLayout(playback_btn_layout)

        # Playback position
        self._lbl_playback_position = QLabel("00:00 / 00:00")
        self._lbl_playback_position.setAlignment(Qt.AlignCenter)
        playback_layout.addWidget(self._lbl_playback_position)

        layout.addWidget(playback_group)

        # Transcription Group
        transcription_group = QGroupBox("Transcription")
        transcription_layout = QVBoxLayout(transcription_group)

        # Transcribe button
        btn_transcribe_layout = QHBoxLayout()

        self._btn_transcribe = QPushButton("Transcribe")
        self._btn_transcribe.clicked.connect(self._transcribe_selected)
        self._btn_transcribe.setEnabled(False)
        btn_transcribe_layout.addWidget(self._btn_transcribe)

        self._btn_save_transcript = QPushButton("Save")
        self._btn_save_transcript.clicked.connect(self._save_transcript)
        self._btn_save_transcript.setEnabled(False)
        btn_transcribe_layout.addWidget(self._btn_save_transcript)

        transcription_layout.addLayout(btn_transcribe_layout)

        # Transcript editor
        self._transcript_edit = QTextEdit()
        self._transcript_edit.setPlaceholderText("Transcript will appear here...")
        self._transcript_edit.setEnabled(False)
        transcription_layout.addWidget(self._transcript_edit)

        layout.addWidget(transcription_group)

        # Stretch to fill remaining space
        layout.addStretch()

        return panel

    def _setup_toolbar(self):
        """Set up the toolbar."""
        toolbar = QToolBar()
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        # Settings action
        settings_action = QAction("Settings", self)
        settings_action.triggered.connect(self._show_settings)
        toolbar.addAction(settings_action)

    def _setup_statusbar(self):
        """Set up the status bar."""
        self._statusbar = QStatusBar()
        self.setStatusBar(self._statusbar)
        self._statusbar.showMessage("Ready")

    def _setup_callbacks(self):
        """Set up service callbacks."""
        # Recording service callbacks
        self._recording_service.set_callbacks(
            on_state_change=self._on_recording_state_change,
            on_duration_update=self._on_duration_update
        )

        # Connect transcription signals to UI methods (thread-safe)
        self.transcription_progress.connect(self._on_transcription_progress)
        self.transcription_complete.connect(self._on_transcription_complete)
        self.transcription_error.connect(self._on_transcription_error)

        # Transcription service callbacks emit signals (called from worker thread)
        self._transcription_service.set_callbacks(
            on_progress=lambda rid, status: self.transcription_progress.emit(rid, status),
            on_complete=lambda rid, text: self.transcription_complete.emit(rid, text),
            on_error=lambda rid, err: self.transcription_error.emit(rid, err)
        )

        # Media player signals
        self._media_player.positionChanged.connect(self._on_playback_position_changed)
        self._media_player.playbackStateChanged.connect(self._on_playback_state_changed)

    def _refresh_books(self):
        """Refresh the books tree."""
        self._tree_widget.clear()

        books = self._db.get_all_books()
        for book in books:
            book_item = QTreeWidgetItem([book.title])
            book_item.setData(0, Qt.UserRole, ("book", book.id))
            self._tree_widget.addTopLevelItem(book_item)

            # Add sections
            sections = self._db.get_sections_by_book(book.id)
            for section in sections:
                section_item = QTreeWidgetItem([section.title])
                section_item.setData(0, Qt.UserRole, ("section", section.id))
                book_item.addChild(section_item)

        self._tree_widget.expandAll()

    def _refresh_recordings(self):
        """Refresh the recordings list."""
        self._recordings_list.clear()

        if self._current_section is None:
            self._recordings_header.setText("Recordings")
            return

        self._recordings_header.setText(f"Recordings - {self._current_section.title}")

        recordings = self._db.get_recordings_by_section(self._current_section.id)
        for recording in recordings:
            duration = self._file_service.format_duration(recording.duration)
            has_transcript = "✓" if recording.transcript else ""

            item = QListWidgetItem(f"{recording.file_path.split('/')[-1].split('\\')[-1]} [{duration}] {has_transcript}")
            item.setData(Qt.UserRole, recording.id)
            self._recordings_list.addItem(item)

    @Slot(QTreeWidgetItem, int)
    def _on_tree_item_clicked(self, item: QTreeWidgetItem, column: int):
        """Handle tree item click."""
        data = item.data(0, Qt.UserRole)
        if data is None:
            return

        item_type, item_id = data

        if item_type == "book":
            self._current_book = self._db.get_book(item_id)
            self._current_section = None
            self._btn_add_section.setEnabled(True)
            self._btn_record.setEnabled(False)
            self._btn_record.setStyleSheet("QPushButton { background-color: #d98880; color: white; padding: 10px; } QPushButton:hover { background-color: #e74c3c; }")
            self._recordings_list.clear()
            self._recordings_header.setText(f"Recordings - {self._current_book.title}")

        elif item_type == "section":
            self._current_section = self._db.get_section(item_id)
            self._current_book = self._db.get_book(self._current_section.book_id)
            self._btn_add_section.setEnabled(True)
            self._btn_record.setEnabled(True)
            self._btn_record.setStyleSheet("QPushButton { background-color: #e74c3c; color: white; padding: 10px; } QPushButton:hover { background-color: #c0392b; }")
            self._refresh_recordings()

    @Slot(QListWidgetItem)
    def _on_recording_clicked(self, item: QListWidgetItem):
        """Handle recording item click."""
        recording_id = item.data(Qt.UserRole)
        self._current_recording = self._db.get_recording(recording_id)

        if self._current_recording:
            self._btn_play.setEnabled(True)
            self._btn_transcribe.setEnabled(True)
            self._transcript_edit.setEnabled(True)
            self._btn_save_transcript.setEnabled(True)

            # Load transcript
            transcript = self._current_recording.transcript or ""
            self._transcript_edit.setPlainText(transcript)

    @Slot(QListWidgetItem)
    def _play_selected_recording(self, item: QListWidgetItem = None):
        """Play the selected recording."""
        if self._current_recording is None:
            return

        file_path = self._current_recording.file_path
        if not self._file_service.file_exists(file_path):
            QMessageBox.warning(self, "Error", "Recording file not found.")
            return

        self._media_player.setSource(QUrl.fromLocalFile(file_path))
        self._media_player.play()
        self._btn_stop_playback.setEnabled(True)

    def _stop_playback(self):
        """Stop audio playback."""
        self._media_player.stop()
        self._btn_stop_playback.setEnabled(False)

    @Slot(int)
    def _on_playback_position_changed(self, position: int):
        """Handle playback position change."""
        duration = self._media_player.duration()
        pos_str = self._file_service.format_duration(position / 1000)
        dur_str = self._file_service.format_duration(duration / 1000)
        self._lbl_playback_position.setText(f"{pos_str} / {dur_str}")

    @Slot(QMediaPlayer.PlaybackState)
    def _on_playback_state_changed(self, state: QMediaPlayer.PlaybackState):
        """Handle playback state change."""
        if state == QMediaPlayer.StoppedState:
            self._btn_stop_playback.setEnabled(False)
            self._lbl_playback_position.setText("00:00 / 00:00")

    def _toggle_recording(self):
        """Toggle recording on/off."""
        if self._recording_service.is_recording:
            self._stop_recording()
        else:
            self._start_recording()

    def _start_recording(self):
        """Start recording."""
        if self._current_section is None:
            QMessageBox.warning(self, "Error", "Please select a section first.")
            return

        success = self._recording_service.start_recording(
            section_id=self._current_section.id,
            book_title=self._current_book.title if self._current_book else "",
            section_title=self._current_section.title
        )

        if success:
            self._btn_record.setText("Recording...")
            self._btn_record.setStyleSheet("background-color: #e74c3c; color: white; padding: 10px;")
            self._btn_pause.setEnabled(True)
            self._btn_stop.setEnabled(True)
            self._duration_timer.start(100)

    def _pause_recording(self):
        """Pause/resume recording."""
        if self._recording_service.is_paused:
            self._recording_service.resume_recording()
            self._btn_pause.setText("Pause")
        else:
            self._recording_service.pause_recording()
            self._btn_pause.setText("Resume")

    def _stop_recording(self):
        """Stop recording and save."""
        self._duration_timer.stop()
        file_path = self._recording_service.stop_recording()

        if file_path:
            self._statusbar.showMessage(f"Recording saved: {file_path}")
            self._refresh_recordings()

            # Auto-transcribe if enabled
            if self._settings.auto_transcribe:
                # Get the recording that was just created
                recordings = self._db.get_recordings_by_section(self._current_section.id)
                if recordings:
                    latest_recording = recordings[-1]
                    self._transcription_service.transcribe_async(latest_recording.id)

        self._btn_record.setText("Record")
        self._btn_record.setStyleSheet("QPushButton { background-color: #e74c3c; color: white; padding: 10px; } QPushButton:hover { background-color: #c0392b; }")
        self._btn_pause.setEnabled(False)
        self._btn_pause.setText("Pause")
        self._btn_stop.setEnabled(False)
        self._lbl_duration.setText("00:00")
        self._lbl_recording_status.setText("Ready")

    def _update_recording_duration(self):
        """Update the recording duration display."""
        duration = self._recording_service.duration
        self._lbl_duration.setText(self._file_service.format_duration(duration))

    @Slot(str)
    def _on_recording_state_change(self, state: str):
        """Handle recording state change."""
        if state == RecordingState.RECORDING:
            self._lbl_recording_status.setText("Recording")
        elif state == RecordingState.PAUSED:
            self._lbl_recording_status.setText("Paused")
        else:
            self._lbl_recording_status.setText("Ready")

    @Slot(float)
    def _on_duration_update(self, duration: float):
        """Handle recording duration update."""
        self._lbl_duration.setText(self._file_service.format_duration(duration))

    def _transcribe_selected(self):
        """Transcribe the selected recording."""
        if self._current_recording is None:
            return

        self._btn_transcribe.setEnabled(False)
        self._btn_transcribe.setText("Transcribing...")
        self._statusbar.showMessage("Transcribing...")

        self._transcription_service.transcribe_async(
            self._current_recording.id,
            language=self._settings.transcription_language
        )

    @Slot(int, str)
    def _on_transcription_progress(self, recording_id: int, status: str):
        """Handle transcription progress update."""
        self._statusbar.showMessage(f"Transcribing: {status}")

    @Slot(int, str)
    def _on_transcription_complete(self, recording_id: int, transcript: str):
        """Handle transcription completion."""
        self._btn_transcribe.setEnabled(True)
        self._btn_transcribe.setText("Transcribe")
        self._statusbar.showMessage("Transcription complete")

        if self._current_recording and self._current_recording.id == recording_id:
            self._transcript_edit.setPlainText(transcript)

        self._refresh_recordings()

    @Slot(int, str)
    def _on_transcription_error(self, recording_id: int, error: str):
        """Handle transcription error."""
        self._btn_transcribe.setEnabled(True)
        self._btn_transcribe.setText("Transcribe")
        self._statusbar.showMessage(f"Transcription error: {error}")
        QMessageBox.warning(self, "Transcription Error", error)

    def _save_transcript(self):
        """Save the edited transcript."""
        if self._current_recording is None:
            return

        transcript = self._transcript_edit.toPlainText()
        self._transcription_service.update_transcript(
            self._current_recording.id,
            transcript
        )
        self._statusbar.showMessage("Transcript saved")
        self._refresh_recordings()

    def _add_book(self):
        """Add a new book."""
        dialog = BookDialog(self)
        if dialog.exec():
            title, description = dialog.get_values()
            self._db.create_book(title, description)
            self._refresh_books()

    def _add_section(self):
        """Add a new section to the current book."""
        if self._current_book is None:
            QMessageBox.warning(self, "Error", "Please select a book first.")
            return

        dialog = SectionDialog(self)
        if dialog.exec():
            title, notes = dialog.get_values()
            sections = self._db.get_sections_by_book(self._current_book.id)
            order_index = len(sections)
            self._db.create_section(
                self._current_book.id,
                title,
                order_index=order_index,
                notes=notes
            )
            self._refresh_books()

    def _show_tree_context_menu(self, position):
        """Show context menu for tree items."""
        item = self._tree_widget.itemAt(position)
        if item is None:
            return

        data = item.data(0, Qt.UserRole)
        if data is None:
            return

        item_type, item_id = data
        menu = QMenu()

        if item_type == "book":
            edit_action = menu.addAction("Edit Book")
            delete_action = menu.addAction("Delete Book")

            action = menu.exec(self._tree_widget.mapToGlobal(position))

            if action == edit_action:
                self._edit_book(item_id)
            elif action == delete_action:
                self._delete_book(item_id)

        elif item_type == "section":
            edit_action = menu.addAction("Edit Section")
            delete_action = menu.addAction("Delete Section")

            action = menu.exec(self._tree_widget.mapToGlobal(position))

            if action == edit_action:
                self._edit_section(item_id)
            elif action == delete_action:
                self._delete_section(item_id)

    def _show_recordings_context_menu(self, position):
        """Show context menu for recordings."""
        item = self._recordings_list.itemAt(position)
        if item is None:
            return

        recording_id = item.data(Qt.UserRole)
        menu = QMenu()

        play_action = menu.addAction("Play")
        transcribe_action = menu.addAction("Transcribe")
        menu.addSeparator()
        rename_action = menu.addAction("Rename")
        delete_action = menu.addAction("Delete")

        action = menu.exec(self._recordings_list.mapToGlobal(position))

        if action == play_action:
            self._current_recording = self._db.get_recording(recording_id)
            self._play_selected_recording()
        elif action == transcribe_action:
            self._current_recording = self._db.get_recording(recording_id)
            self._transcribe_selected()
        elif action == rename_action:
            self._rename_recording(recording_id)
        elif action == delete_action:
            self._delete_recording(recording_id)

    def _edit_book(self, book_id: int):
        """Edit a book."""
        book = self._db.get_book(book_id)
        if book is None:
            return

        dialog = BookDialog(self, book.title, book.description)
        if dialog.exec():
            title, description = dialog.get_values()
            self._db.update_book(book_id, title, description)
            self._refresh_books()

    def _delete_book(self, book_id: int):
        """Delete a book."""
        book = self._db.get_book(book_id)
        if book is None:
            return

        reply = QMessageBox.question(
            self,
            "Delete Book",
            f"Are you sure you want to delete '{book.title}' and all its sections and recordings?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self._db.delete_book(book_id)
            self._current_book = None
            self._current_section = None
            self._refresh_books()
            self._recordings_list.clear()

    def _edit_section(self, section_id: int):
        """Edit a section."""
        section = self._db.get_section(section_id)
        if section is None:
            return

        dialog = SectionDialog(self, section.title, section.notes)
        if dialog.exec():
            title, notes = dialog.get_values()
            self._db.update_section(section_id, title=title, notes=notes)
            self._refresh_books()

    def _delete_section(self, section_id: int):
        """Delete a section."""
        section = self._db.get_section(section_id)
        if section is None:
            return

        reply = QMessageBox.question(
            self,
            "Delete Section",
            f"Are you sure you want to delete '{section.title}' and all its recordings?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self._db.delete_section(section_id)
            if self._current_section and self._current_section.id == section_id:
                self._current_section = None
            self._refresh_books()
            self._refresh_recordings()

    def _rename_recording(self, recording_id: int):
        """Rename a recording."""
        recording = self._db.get_recording(recording_id)
        if recording is None:
            return

        current_name = recording.file_path.split("/")[-1].split("\\")[-1]
        current_name = current_name.rsplit(".", 1)[0]  # Remove extension

        new_name, ok = QInputDialog.getText(
            self,
            "Rename Recording",
            "New name:",
            text=current_name
        )

        if ok and new_name:
            result = self._file_service.rename_recording(recording_id, new_name)
            if result:
                self._refresh_recordings()
            else:
                QMessageBox.warning(self, "Error", "Failed to rename recording.")

    def _delete_recording(self, recording_id: int):
        """Delete a recording."""
        reply = QMessageBox.question(
            self,
            "Delete Recording",
            "Are you sure you want to delete this recording?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            # Stop playback and release file handle before deleting
            self._media_player.stop()
            self._media_player.setSource(QUrl())  # Clear source to release file

            if not self._file_service.delete_recording_file(recording_id):
                QMessageBox.warning(self, "Error", "Failed to delete recording file. It may be in use by another program.")
                return

            if self._current_recording and self._current_recording.id == recording_id:
                self._current_recording = None
                self._transcript_edit.clear()
                self._btn_play.setEnabled(False)
                self._btn_transcribe.setEnabled(False)
            self._refresh_recordings()

    def _show_settings(self):
        """Show the settings dialog."""
        dialog = SettingsDialog(self)
        dialog.exec()

    def closeEvent(self, event):
        """Handle window close event."""
        # Stop any ongoing recording
        if self._recording_service.is_recording or self._recording_service.is_paused:
            reply = QMessageBox.question(
                self,
                "Recording in Progress",
                "A recording is in progress. Do you want to save it before closing?",
                QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel
            )

            if reply == QMessageBox.Yes:
                self._stop_recording()
            elif reply == QMessageBox.Cancel:
                event.ignore()
                return
            else:
                self._recording_service.cancel_recording()

        # Stop playback
        self._media_player.stop()

        event.accept()
