"""Recording service for audio capture and management."""

import os
import time
import threading
from pathlib import Path
from typing import Callable, Optional
from datetime import datetime

import numpy as np
import sounddevice as sd
from scipy.io import wavfile

from core import get_settings
from database import get_database


class RecordingState:
    """Enum-like class for recording states."""

    IDLE = "idle"
    RECORDING = "recording"
    PAUSED = "paused"


class RecordingService:
    """Service for recording audio."""

    def __init__(self):
        """Initialize the recording service."""
        self._settings = get_settings()
        self._db = get_database()

        # Recording state
        self._state = RecordingState.IDLE
        self._audio_data = []
        self._start_time = None
        self._pause_time = None
        self._total_pause_duration = 0.0

        # Audio stream
        self._stream = None
        self._lock = threading.Lock()

        # Callbacks
        self._on_state_change: Optional[Callable[[str], None]] = None
        self._on_duration_update: Optional[Callable[[float], None]] = None

        # Recording metadata
        self._current_section_id: Optional[int] = None
        self._current_book_title: Optional[str] = None
        self._current_section_title: Optional[str] = None

    @property
    def state(self) -> str:
        """Get the current recording state."""
        return self._state

    @property
    def is_recording(self) -> bool:
        """Check if currently recording."""
        return self._state == RecordingState.RECORDING

    @property
    def is_paused(self) -> bool:
        """Check if recording is paused."""
        return self._state == RecordingState.PAUSED

    @property
    def duration(self) -> float:
        """Get the current recording duration in seconds."""
        if self._start_time is None:
            return 0.0

        if self._state == RecordingState.PAUSED:
            return self._pause_time - self._start_time - self._total_pause_duration
        elif self._state == RecordingState.RECORDING:
            return time.time() - self._start_time - self._total_pause_duration
        else:
            return 0.0

    def set_callbacks(
        self,
        on_state_change: Callable[[str], None] = None,
        on_duration_update: Callable[[float], None] = None
    ):
        """Set callback functions.

        Args:
            on_state_change: Called when recording state changes.
            on_duration_update: Called periodically with current duration.
        """
        self._on_state_change = on_state_change
        self._on_duration_update = on_duration_update

    def get_input_devices(self) -> list[dict]:
        """Get list of available input devices.

        Returns:
            List of dictionaries with device info.
        """
        devices = []
        for i, device in enumerate(sd.query_devices()):
            if device["max_input_channels"] > 0:
                devices.append({
                    "index": i,
                    "name": device["name"],
                    "channels": device["max_input_channels"],
                    "sample_rate": device["default_samplerate"],
                })
        return devices

    def get_default_device(self) -> Optional[dict]:
        """Get the default input device.

        Returns:
            Device info dictionary or None.
        """
        try:
            device_id = sd.default.device[0]
            if device_id is not None:
                device = sd.query_devices(device_id)
                return {
                    "index": device_id,
                    "name": device["name"],
                    "channels": device["max_input_channels"],
                    "sample_rate": device["default_samplerate"],
                }
        except Exception:
            pass
        return None

    def start_recording(
        self,
        section_id: int,
        book_title: str = "",
        section_title: str = ""
    ) -> bool:
        """Start recording audio.

        Args:
            section_id: The section ID to associate with this recording.
            book_title: The book title (for folder organization).
            section_title: The section title (for folder organization).

        Returns:
            True if recording started successfully.
        """
        if self._state != RecordingState.IDLE:
            return False

        self._current_section_id = section_id
        self._current_book_title = book_title
        self._current_section_title = section_title

        # Clear previous data
        self._audio_data = []
        self._total_pause_duration = 0.0

        # Get settings
        sample_rate = self._settings.sample_rate
        device = self._settings.microphone_device

        # Determine device index
        device_index = None
        if device:
            try:
                device_index = int(device)
            except ValueError:
                # Try to find device by name
                for dev in self.get_input_devices():
                    if dev["name"] == device:
                        device_index = dev["index"]
                        break

        try:
            # Create audio callback
            def audio_callback(indata, frames, time_info, status):
                if self._state == RecordingState.RECORDING:
                    with self._lock:
                        self._audio_data.append(indata.copy())

            # Start stream
            self._stream = sd.InputStream(
                samplerate=sample_rate,
                channels=1,
                dtype=np.float32,
                device=device_index,
                callback=audio_callback
            )
            self._stream.start()

            self._state = RecordingState.RECORDING
            self._start_time = time.time()

            if self._on_state_change:
                self._on_state_change(self._state)

            return True

        except Exception as e:
            print(f"Error starting recording: {e}")
            return False

    def pause_recording(self) -> bool:
        """Pause the current recording.

        Returns:
            True if paused successfully.
        """
        if self._state != RecordingState.RECORDING:
            return False

        self._pause_time = time.time()
        self._state = RecordingState.PAUSED

        if self._on_state_change:
            self._on_state_change(self._state)

        return True

    def resume_recording(self) -> bool:
        """Resume a paused recording.

        Returns:
            True if resumed successfully.
        """
        if self._state != RecordingState.PAUSED:
            return False

        # Add pause duration to total
        self._total_pause_duration += time.time() - self._pause_time
        self._state = RecordingState.RECORDING

        if self._on_state_change:
            self._on_state_change(self._state)

        return True

    def stop_recording(self) -> Optional[str]:
        """Stop recording and save the file.

        Returns:
            Path to the saved file, or None if failed.
        """
        if self._state == RecordingState.IDLE:
            return None

        # Stop the stream
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None

        # Get audio data
        with self._lock:
            if not self._audio_data:
                self._state = RecordingState.IDLE
                return None

            audio_array = np.concatenate(self._audio_data, axis=0)

        # Calculate duration
        sample_rate = self._settings.sample_rate
        duration = len(audio_array) / sample_rate

        # Generate file path
        file_path = self._generate_file_path()

        # Save the audio file
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(file_path), exist_ok=True)

            # Convert to 16-bit PCM for WAV
            audio_int16 = (audio_array * 32767).astype(np.int16)
            wavfile.write(file_path, sample_rate, audio_int16)

            # Create database entry
            self._db.create_recording(
                section_id=self._current_section_id,
                file_path=file_path,
                duration=duration
            )

            # Reset state
            self._state = RecordingState.IDLE
            self._audio_data = []
            self._start_time = None

            if self._on_state_change:
                self._on_state_change(self._state)

            return file_path

        except Exception as e:
            print(f"Error saving recording: {e}")
            self._state = RecordingState.IDLE
            return None

    def cancel_recording(self):
        """Cancel the current recording without saving."""
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None

        self._state = RecordingState.IDLE
        self._audio_data = []
        self._start_time = None

        if self._on_state_change:
            self._on_state_change(self._state)

    def _generate_file_path(self) -> str:
        """Generate a file path for the recording.

        Returns:
            Full path to the recording file.
        """
        base_folder = self._settings.recordings_folder
        audio_format = self._settings.audio_format

        # Sanitize folder names
        book_folder = self._sanitize_filename(self._current_book_title or "Unknown_Book")
        section_folder = self._sanitize_filename(self._current_section_title or "Unknown_Section")

        # Create folder path
        folder_path = base_folder / book_folder / section_folder

        # Generate unique filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"recording_{timestamp}.{audio_format}"

        return str(folder_path / filename)

    @staticmethod
    def _sanitize_filename(name: str) -> str:
        """Sanitize a string for use as a filename.

        Args:
            name: The original name.

        Returns:
            Sanitized name safe for filesystem.
        """
        # Replace invalid characters
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            name = name.replace(char, "_")

        # Replace spaces with underscores
        name = name.replace(" ", "_")

        # Remove leading/trailing whitespace and dots
        name = name.strip(". ")

        return name or "untitled"


# Global service instance
_recording_service = None


def get_recording_service() -> RecordingService:
    """Get the global recording service instance."""
    global _recording_service
    if _recording_service is None:
        _recording_service = RecordingService()
    return _recording_service
