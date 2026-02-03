"""Database connection and session management."""

import os
from pathlib import Path
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from .models import Base, Book, Section, Recording, Setting


class Database:
    """Database manager handling connections and sessions."""

    def __init__(self, db_path: str = None):
        """Initialize the database connection.

        Args:
            db_path: Path to the SQLite database file.
                     If None, uses default location in app directory.
        """
        if db_path is None:
            app_dir = Path(__file__).parent.parent
            db_path = str(app_dir / "app_data.db")

        self.db_path = db_path
        self.engine = create_engine(
            f"sqlite:///{db_path}",
            echo=False,
            connect_args={"check_same_thread": False}
        )
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )

    def create_tables(self):
        """Create all database tables."""
        Base.metadata.create_all(bind=self.engine)

    @contextmanager
    def get_session(self):
        """Get a database session context manager."""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    # Book CRUD operations
    def create_book(self, title: str, description: str = None) -> Book:
        """Create a new book."""
        with self.get_session() as session:
            book = Book(title=title, description=description)
            session.add(book)
            session.flush()
            book_id = book.id
        return self.get_book(book_id)

    def get_book(self, book_id: int) -> Book:
        """Get a book by ID."""
        with self.get_session() as session:
            book = session.query(Book).filter(Book.id == book_id).first()
            if book:
                session.expunge(book)
            return book

    def get_all_books(self) -> list[Book]:
        """Get all books."""
        with self.get_session() as session:
            books = session.query(Book).order_by(Book.title).all()
            for book in books:
                session.expunge(book)
            return books

    def update_book(self, book_id: int, title: str = None, description: str = None) -> Book:
        """Update a book's details."""
        with self.get_session() as session:
            book = session.query(Book).filter(Book.id == book_id).first()
            if book:
                if title is not None:
                    book.title = title
                if description is not None:
                    book.description = description
        return self.get_book(book_id)

    def delete_book(self, book_id: int) -> bool:
        """Delete a book and all its sections and recordings."""
        with self.get_session() as session:
            book = session.query(Book).filter(Book.id == book_id).first()
            if book:
                session.delete(book)
                return True
            return False

    # Section CRUD operations
    def create_section(self, book_id: int, title: str, order_index: int = 0, notes: str = None) -> Section:
        """Create a new section in a book."""
        with self.get_session() as session:
            section = Section(
                book_id=book_id,
                title=title,
                order_index=order_index,
                notes=notes
            )
            session.add(section)
            session.flush()
            section_id = section.id
        return self.get_section(section_id)

    def get_section(self, section_id: int) -> Section:
        """Get a section by ID."""
        with self.get_session() as session:
            section = session.query(Section).filter(Section.id == section_id).first()
            if section:
                session.expunge(section)
            return section

    def get_sections_by_book(self, book_id: int) -> list[Section]:
        """Get all sections for a book."""
        with self.get_session() as session:
            sections = session.query(Section).filter(
                Section.book_id == book_id
            ).order_by(Section.order_index).all()
            for section in sections:
                session.expunge(section)
            return sections

    def update_section(
        self,
        section_id: int,
        title: str = None,
        order_index: int = None,
        notes: str = None
    ) -> Section:
        """Update a section's details."""
        with self.get_session() as session:
            section = session.query(Section).filter(Section.id == section_id).first()
            if section:
                if title is not None:
                    section.title = title
                if order_index is not None:
                    section.order_index = order_index
                if notes is not None:
                    section.notes = notes
        return self.get_section(section_id)

    def delete_section(self, section_id: int) -> bool:
        """Delete a section and all its recordings."""
        with self.get_session() as session:
            section = session.query(Section).filter(Section.id == section_id).first()
            if section:
                session.delete(section)
                return True
            return False

    # Recording CRUD operations
    def create_recording(
        self,
        section_id: int,
        file_path: str,
        duration: float = None,
        transcript: str = None
    ) -> Recording:
        """Create a new recording entry."""
        with self.get_session() as session:
            recording = Recording(
                section_id=section_id,
                file_path=file_path,
                duration=duration,
                transcript=transcript
            )
            session.add(recording)
            session.flush()
            recording_id = recording.id
        return self.get_recording(recording_id)

    def get_recording(self, recording_id: int) -> Recording:
        """Get a recording by ID."""
        with self.get_session() as session:
            recording = session.query(Recording).filter(Recording.id == recording_id).first()
            if recording:
                session.expunge(recording)
            return recording

    def get_recordings_by_section(self, section_id: int) -> list[Recording]:
        """Get all recordings for a section."""
        with self.get_session() as session:
            recordings = session.query(Recording).filter(
                Recording.section_id == section_id
            ).order_by(Recording.created_at).all()
            for rec in recordings:
                session.expunge(rec)
            return recordings

    def update_recording(
        self,
        recording_id: int,
        file_path: str = None,
        duration: float = None,
        transcript: str = None,
        section_id: int = None
    ) -> Recording:
        """Update a recording's details."""
        with self.get_session() as session:
            recording = session.query(Recording).filter(Recording.id == recording_id).first()
            if recording:
                if file_path is not None:
                    recording.file_path = file_path
                if duration is not None:
                    recording.duration = duration
                if transcript is not None:
                    recording.transcript = transcript
                if section_id is not None:
                    recording.section_id = section_id
        return self.get_recording(recording_id)

    def delete_recording(self, recording_id: int) -> bool:
        """Delete a recording entry."""
        with self.get_session() as session:
            recording = session.query(Recording).filter(Recording.id == recording_id).first()
            if recording:
                session.delete(recording)
                return True
            return False

    # Settings operations
    def get_setting(self, key: str, default: str = None) -> str:
        """Get a setting value by key."""
        with self.get_session() as session:
            setting = session.query(Setting).filter(Setting.key == key).first()
            return setting.value if setting else default

    def set_setting(self, key: str, value: str):
        """Set a setting value."""
        with self.get_session() as session:
            setting = session.query(Setting).filter(Setting.key == key).first()
            if setting:
                setting.value = value
            else:
                setting = Setting(key=key, value=value)
                session.add(setting)

    def get_all_settings(self) -> dict[str, str]:
        """Get all settings as a dictionary."""
        with self.get_session() as session:
            settings = session.query(Setting).all()
            return {s.key: s.value for s in settings}


# Global database instance
_db_instance = None


def get_database() -> Database:
    """Get the global database instance."""
    global _db_instance
    if _db_instance is None:
        _db_instance = Database()
        _db_instance.create_tables()
    return _db_instance


def init_database(db_path: str = None) -> Database:
    """Initialize the database with a specific path."""
    global _db_instance
    _db_instance = Database(db_path)
    _db_instance.create_tables()
    return _db_instance
