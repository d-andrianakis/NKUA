"""File service for managing recording files."""

import os
import shutil
import time
from pathlib import Path
from typing import Optional

from core import get_settings
from database import get_database, Recording


class FileService:
    """Service for managing recording files on the filesystem."""

    def __init__(self):
        """Initialize the file service."""
        self._settings = get_settings()
        self._db = get_database()

    def get_recordings_folder(self) -> Path:
        """Get the base recordings folder.

        Returns:
            Path to the recordings folder.
        """
        folder = self._settings.recordings_folder
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    def ensure_recording_folder(self, book_title: str, section_title: str) -> Path:
        """Ensure the folder structure exists for a recording.

        Args:
            book_title: The book title.
            section_title: The section title.

        Returns:
            Path to the section folder.
        """
        base_folder = self.get_recordings_folder()
        book_folder = self._sanitize_filename(book_title)
        section_folder = self._sanitize_filename(section_title)

        folder_path = base_folder / book_folder / section_folder
        folder_path.mkdir(parents=True, exist_ok=True)

        return folder_path

    def file_exists(self, file_path: str) -> bool:
        """Check if a recording file exists.

        Args:
            file_path: Path to the file.

        Returns:
            True if file exists.
        """
        return os.path.isfile(file_path)

    def get_file_size(self, file_path: str) -> int:
        """Get the size of a file in bytes.

        Args:
            file_path: Path to the file.

        Returns:
            File size in bytes, or 0 if file doesn't exist.
        """
        if self.file_exists(file_path):
            return os.path.getsize(file_path)
        return 0

    def rename_recording(self, recording_id: int, new_name: str) -> Optional[str]:
        """Rename a recording file.

        Args:
            recording_id: The recording ID.
            new_name: The new filename (without extension).

        Returns:
            New file path, or None if failed.
        """
        recording = self._db.get_recording(recording_id)
        if not recording or not self.file_exists(recording.file_path):
            return None

        old_path = Path(recording.file_path)
        extension = old_path.suffix
        new_filename = self._sanitize_filename(new_name) + extension
        new_path = old_path.parent / new_filename

        try:
            shutil.move(str(old_path), str(new_path))
            self._db.update_recording(recording_id, file_path=str(new_path))
            return str(new_path)
        except Exception as e:
            print(f"Error renaming file: {e}")
            return None

    def delete_recording_file(self, recording_id: int) -> bool:
        """Delete a recording file from the filesystem.

        Args:
            recording_id: The recording ID.

        Returns:
            True if deleted successfully.
        """
        recording = self._db.get_recording(recording_id)
        if not recording:
            return False

        file_path = recording.file_path

        # Try to delete file first (with retries for Windows file locking)
        if self.file_exists(file_path):
            max_retries = 3
            retry_delay = 0.2  # 200ms between retries

            for attempt in range(max_retries):
                try:
                    os.remove(file_path)
                    break
                except PermissionError as e:
                    # File is locked (WinError 32)
                    if attempt < max_retries - 1:
                        time.sleep(retry_delay)
                    else:
                        print(f"Error deleting file: {e}")
                        return False
                except Exception as e:
                    print(f"Error deleting file: {e}")
                    return False

        # Delete from database after successful file deletion
        self._db.delete_recording(recording_id)
        return True

    def move_recording(
        self,
        recording_id: int,
        new_section_id: int,
        new_book_title: str,
        new_section_title: str
    ) -> Optional[str]:
        """Move a recording to a different section.

        Args:
            recording_id: The recording ID.
            new_section_id: The new section ID.
            new_book_title: The new book title.
            new_section_title: The new section title.

        Returns:
            New file path, or None if failed.
        """
        recording = self._db.get_recording(recording_id)
        if not recording or not self.file_exists(recording.file_path):
            return None

        old_path = Path(recording.file_path)
        filename = old_path.name

        # Create new folder structure
        new_folder = self.ensure_recording_folder(new_book_title, new_section_title)
        new_path = new_folder / filename

        # Handle filename collision
        counter = 1
        while new_path.exists():
            stem = old_path.stem
            suffix = old_path.suffix
            new_path = new_folder / f"{stem}_{counter}{suffix}"
            counter += 1

        try:
            shutil.move(str(old_path), str(new_path))
            self._db.update_recording(
                recording_id,
                file_path=str(new_path),
                section_id=new_section_id
            )
            return str(new_path)
        except Exception as e:
            print(f"Error moving file: {e}")
            return None

    def copy_recording(
        self,
        recording_id: int,
        new_section_id: int,
        new_book_title: str,
        new_section_title: str
    ) -> Optional[int]:
        """Copy a recording to a different section.

        Args:
            recording_id: The recording ID.
            new_section_id: The new section ID.
            new_book_title: The new book title.
            new_section_title: The new section title.

        Returns:
            New recording ID, or None if failed.
        """
        recording = self._db.get_recording(recording_id)
        if not recording or not self.file_exists(recording.file_path):
            return None

        old_path = Path(recording.file_path)
        filename = old_path.name

        # Create new folder structure
        new_folder = self.ensure_recording_folder(new_book_title, new_section_title)
        new_path = new_folder / filename

        # Handle filename collision
        counter = 1
        while new_path.exists():
            stem = old_path.stem
            suffix = old_path.suffix
            new_path = new_folder / f"{stem}_{counter}{suffix}"
            counter += 1

        try:
            shutil.copy2(str(old_path), str(new_path))
            new_recording = self._db.create_recording(
                section_id=new_section_id,
                file_path=str(new_path),
                duration=recording.duration,
                transcript=recording.transcript
            )
            return new_recording.id
        except Exception as e:
            print(f"Error copying file: {e}")
            return None

    def cleanup_empty_folders(self):
        """Remove empty folders in the recordings directory."""
        base_folder = self.get_recordings_folder()

        for dirpath, dirnames, filenames in os.walk(base_folder, topdown=False):
            if not dirnames and not filenames and dirpath != str(base_folder):
                try:
                    os.rmdir(dirpath)
                except Exception:
                    pass

    def get_total_size(self) -> int:
        """Get total size of all recordings.

        Returns:
            Total size in bytes.
        """
        total = 0
        base_folder = self.get_recordings_folder()

        for dirpath, dirnames, filenames in os.walk(base_folder):
            for filename in filenames:
                filepath = os.path.join(dirpath, filename)
                total += os.path.getsize(filepath)

        return total

    def format_size(self, size_bytes: int) -> str:
        """Format file size for display.

        Args:
            size_bytes: Size in bytes.

        Returns:
            Human-readable size string.
        """
        for unit in ["B", "KB", "MB", "GB"]:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"

    def format_duration(self, seconds: float) -> str:
        """Format duration for display.

        Args:
            seconds: Duration in seconds.

        Returns:
            Formatted duration string (MM:SS or HH:MM:SS).
        """
        if seconds is None:
            return "00:00"

        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)

        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        return f"{minutes:02d}:{secs:02d}"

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
_file_service = None


def get_file_service() -> FileService:
    """Get the global file service instance."""
    global _file_service
    if _file_service is None:
        _file_service = FileService()
    return _file_service
