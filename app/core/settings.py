"""Settings manager for the Speech Recording & Transcription App."""

from pathlib import Path
from typing import Optional
from database import get_database


class SettingsKeys:
    """Constants for settings keys."""

    RECORDINGS_FOLDER = "recordings_folder"
    MICROPHONE_DEVICE = "microphone_device"
    AUDIO_FORMAT = "audio_format"
    SAMPLE_RATE = "sample_rate"
    TRANSCRIPTION_LANGUAGE = "transcription_language"
    THEME = "theme"
    AUTO_TRANSCRIBE = "auto_transcribe"


class Settings:
    """Application settings manager."""

    # Default values
    DEFAULTS = {
        SettingsKeys.RECORDINGS_FOLDER: str(Path(__file__).parent.parent / "recordings"),
        SettingsKeys.MICROPHONE_DEVICE: "",  # Empty means default device
        SettingsKeys.AUDIO_FORMAT: "wav",
        SettingsKeys.SAMPLE_RATE: "44100",
        SettingsKeys.TRANSCRIPTION_LANGUAGE: "en",  # en, de, el
        SettingsKeys.THEME: "light",
        SettingsKeys.AUTO_TRANSCRIBE: "false",
    }

    # Supported transcription languages
    SUPPORTED_LANGUAGES = {
        "en": "English",
        "de": "German",
        "el": "Greek",
    }

    def __init__(self):
        """Initialize the settings manager."""
        self._db = get_database()
        self._init_defaults()

    def _init_defaults(self):
        """Initialize default settings if not already set."""
        for key, default_value in self.DEFAULTS.items():
            if self._db.get_setting(key) is None:
                self._db.set_setting(key, default_value)

    def get(self, key: str, default: str = None) -> Optional[str]:
        """Get a setting value.

        Args:
            key: The setting key.
            default: Default value if setting doesn't exist.

        Returns:
            The setting value or default.
        """
        value = self._db.get_setting(key)
        if value is None:
            return default or self.DEFAULTS.get(key)
        return value

    def set(self, key: str, value: str):
        """Set a setting value.

        Args:
            key: The setting key.
            value: The value to set.
        """
        self._db.set_setting(key, str(value))

    def get_all(self) -> dict[str, str]:
        """Get all settings.

        Returns:
            Dictionary of all settings.
        """
        settings = self._db.get_all_settings()
        # Fill in defaults for any missing settings
        for key, default in self.DEFAULTS.items():
            if key not in settings:
                settings[key] = default
        return settings

    # Convenience properties
    @property
    def recordings_folder(self) -> Path:
        """Get the recordings folder path."""
        return Path(self.get(SettingsKeys.RECORDINGS_FOLDER))

    @recordings_folder.setter
    def recordings_folder(self, value: Path):
        """Set the recordings folder path."""
        self.set(SettingsKeys.RECORDINGS_FOLDER, str(value))

    @property
    def microphone_device(self) -> str:
        """Get the selected microphone device."""
        return self.get(SettingsKeys.MICROPHONE_DEVICE, "")

    @microphone_device.setter
    def microphone_device(self, value: str):
        """Set the microphone device."""
        self.set(SettingsKeys.MICROPHONE_DEVICE, value)

    @property
    def audio_format(self) -> str:
        """Get the audio format (wav, mp3)."""
        return self.get(SettingsKeys.AUDIO_FORMAT, "wav")

    @audio_format.setter
    def audio_format(self, value: str):
        """Set the audio format."""
        self.set(SettingsKeys.AUDIO_FORMAT, value)

    @property
    def sample_rate(self) -> int:
        """Get the sample rate."""
        return int(self.get(SettingsKeys.SAMPLE_RATE, "44100"))

    @sample_rate.setter
    def sample_rate(self, value: int):
        """Set the sample rate."""
        self.set(SettingsKeys.SAMPLE_RATE, str(value))

    @property
    def transcription_language(self) -> str:
        """Get the transcription language code."""
        return self.get(SettingsKeys.TRANSCRIPTION_LANGUAGE, "en")

    @transcription_language.setter
    def transcription_language(self, value: str):
        """Set the transcription language."""
        if value in self.SUPPORTED_LANGUAGES:
            self.set(SettingsKeys.TRANSCRIPTION_LANGUAGE, value)

    @property
    def theme(self) -> str:
        """Get the UI theme."""
        return self.get(SettingsKeys.THEME, "light")

    @theme.setter
    def theme(self, value: str):
        """Set the UI theme."""
        self.set(SettingsKeys.THEME, value)

    @property
    def auto_transcribe(self) -> bool:
        """Get whether auto-transcription is enabled."""
        return self.get(SettingsKeys.AUTO_TRANSCRIBE, "false").lower() == "true"

    @auto_transcribe.setter
    def auto_transcribe(self, value: bool):
        """Set auto-transcription preference."""
        self.set(SettingsKeys.AUTO_TRANSCRIBE, str(value).lower())


# Global settings instance
_settings_instance = None


def get_settings() -> Settings:
    """Get the global settings instance."""
    global _settings_instance
    if _settings_instance is None:
        _settings_instance = Settings()
    return _settings_instance
