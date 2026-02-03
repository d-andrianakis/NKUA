"""Transcription service using OpenAI Whisper."""

import os
import threading
from typing import Callable, Optional
from enum import Enum

import numpy as np
from scipy.io import wavfile

from core import get_settings
from database import get_database


class TranscriptionStatus(Enum):
    """Status of a transcription task."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class TranscriptionService:
    """Service for transcribing audio recordings using Whisper."""

    # Whisper model sizes
    MODEL_SIZES = ["tiny", "base", "small", "medium", "large"]
    DEFAULT_MODEL = "base"

    def __init__(self):
        """Initialize the transcription service."""
        self._settings = get_settings()
        self._db = get_database()
        self._model = None
        self._model_name = self.DEFAULT_MODEL
        self._is_loading = False
        self._load_lock = threading.Lock()

        # Callbacks
        self._on_progress: Optional[Callable[[int, str], None]] = None
        self._on_complete: Optional[Callable[[int, str], None]] = None
        self._on_error: Optional[Callable[[int, str], None]] = None

    def set_callbacks(
        self,
        on_progress: Callable[[int, str], None] = None,
        on_complete: Callable[[int, str], None] = None,
        on_error: Callable[[int, str], None] = None
    ):
        """Set callback functions.

        Args:
            on_progress: Called during transcription (recording_id, status).
            on_complete: Called when transcription completes (recording_id, transcript).
            on_error: Called on error (recording_id, error_message).
        """
        self._on_progress = on_progress
        self._on_complete = on_complete
        self._on_error = on_error

    def load_model(self, model_name: str = None) -> bool:
        """Load the Whisper model.

        Args:
            model_name: Model size (tiny, base, small, medium, large).

        Returns:
            True if model loaded successfully.
        """
        if model_name is None:
            model_name = self._model_name

        if model_name not in self.MODEL_SIZES:
            model_name = self.DEFAULT_MODEL

        with self._load_lock:
            if self._is_loading:
                return False

            if self._model is not None and self._model_name == model_name:
                return True

            self._is_loading = True

        try:
            import whisper
            self._model = whisper.load_model(model_name)
            self._model_name = model_name
            return True
        except ImportError:
            print("Whisper is not installed. Please install openai-whisper.")
            return False
        except Exception as e:
            print(f"Error loading Whisper model: {e}")
            return False
        finally:
            self._is_loading = False

    def is_model_loaded(self) -> bool:
        """Check if the model is loaded.

        Returns:
            True if model is ready.
        """
        return self._model is not None

    def transcribe(self, recording_id: int, language: str = None) -> Optional[str]:
        """Transcribe a recording synchronously.

        Args:
            recording_id: The recording ID to transcribe.
            language: Language code (en, de, el) or None for auto-detect.

        Returns:
            Transcript text, or None if failed.
        """
        recording = self._db.get_recording(recording_id)
        if not recording:
            return None

        if not os.path.isfile(recording.file_path):
            if self._on_error:
                self._on_error(recording_id, "File not found")
            return None

        # Load model if needed
        if not self.is_model_loaded():
            if not self.load_model():
                if self._on_error:
                    self._on_error(recording_id, "Failed to load model")
                return None

        # Get language from settings if not specified
        if language is None:
            language = self._settings.transcription_language

        if self._on_progress:
            self._on_progress(recording_id, "Transcribing...")

        try:
            # Load WAV file directly (no ffmpeg needed)
            audio = self._load_wav_for_whisper(recording.file_path)

            # Transcribe with Whisper using audio array
            result = self._model.transcribe(
                audio,
                language=language,
                fp16=False  # Use FP32 for better compatibility
            )

            transcript = result.get("text", "").strip()

            # Update database
            self._db.update_recording(recording_id, transcript=transcript)

            if self._on_complete:
                self._on_complete(recording_id, transcript)

            return transcript

        except Exception as e:
            error_msg = str(e)
            print(f"Transcription error: {error_msg}")
            if self._on_error:
                self._on_error(recording_id, error_msg)
            return None

    def transcribe_async(self, recording_id: int, language: str = None):
        """Transcribe a recording asynchronously.

        Args:
            recording_id: The recording ID to transcribe.
            language: Language code or None for auto-detect.
        """
        thread = threading.Thread(
            target=self.transcribe,
            args=(recording_id, language),
            daemon=True
        )
        thread.start()

    def batch_transcribe(self, recording_ids: list[int], language: str = None):
        """Transcribe multiple recordings.

        Args:
            recording_ids: List of recording IDs to transcribe.
            language: Language code or None for auto-detect.
        """
        def batch_worker():
            for recording_id in recording_ids:
                self.transcribe(recording_id, language)

        thread = threading.Thread(target=batch_worker, daemon=True)
        thread.start()

    def get_transcript(self, recording_id: int) -> Optional[str]:
        """Get the stored transcript for a recording.

        Args:
            recording_id: The recording ID.

        Returns:
            Transcript text, or None if not available.
        """
        recording = self._db.get_recording(recording_id)
        if recording:
            return recording.transcript
        return None

    def update_transcript(self, recording_id: int, transcript: str) -> bool:
        """Update the transcript for a recording.

        Args:
            recording_id: The recording ID.
            transcript: The new transcript text.

        Returns:
            True if updated successfully.
        """
        recording = self._db.update_recording(recording_id, transcript=transcript)
        return recording is not None

    def clear_transcript(self, recording_id: int) -> bool:
        """Clear the transcript for a recording.

        Args:
            recording_id: The recording ID.

        Returns:
            True if cleared successfully.
        """
        return self.update_transcript(recording_id, "")

    def get_supported_languages(self) -> dict[str, str]:
        """Get supported transcription languages.

        Returns:
            Dictionary of language code to language name.
        """
        return self._settings.SUPPORTED_LANGUAGES.copy()

    def _load_wav_for_whisper(self, file_path: str) -> np.ndarray:
        """Load a WAV file and prepare it for Whisper.

        Whisper expects: 16kHz, mono, float32 normalized to [-1, 1].
        This avoids the need for ffmpeg.

        Args:
            file_path: Path to the WAV file.

        Returns:
            Audio as numpy array ready for Whisper.
        """
        # Read WAV file
        sample_rate, audio = wavfile.read(file_path)

        # Convert to float32 normalized to [-1, 1]
        if audio.dtype == np.int16:
            audio = audio.astype(np.float32) / 32768.0
        elif audio.dtype == np.int32:
            audio = audio.astype(np.float32) / 2147483648.0
        elif audio.dtype != np.float32:
            audio = audio.astype(np.float32)

        # Convert stereo to mono if needed
        if len(audio.shape) > 1:
            audio = audio.mean(axis=1)

        # Resample to 16kHz if needed (Whisper's expected sample rate)
        target_rate = 16000
        if sample_rate != target_rate:
            # Simple linear interpolation resampling
            duration = len(audio) / sample_rate
            target_length = int(duration * target_rate)
            audio = np.interp(
                np.linspace(0, len(audio), target_length),
                np.arange(len(audio)),
                audio
            ).astype(np.float32)

        return audio

    def unload_model(self):
        """Unload the Whisper model to free memory."""
        with self._load_lock:
            self._model = None


# Global service instance
_transcription_service = None


def get_transcription_service() -> TranscriptionService:
    """Get the global transcription service instance."""
    global _transcription_service
    if _transcription_service is None:
        _transcription_service = TranscriptionService()
    return _transcription_service
