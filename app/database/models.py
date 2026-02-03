"""Database models for the Speech Recording & Transcription App."""

from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Float,
    DateTime,
    ForeignKey,
    create_engine,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Book(Base):
    """Model representing a book containing sections."""

    __tablename__ = "books"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    sections = relationship(
        "Section",
        back_populates="book",
        cascade="all, delete-orphan",
        order_by="Section.order_index"
    )

    def __repr__(self):
        return f"<Book(id={self.id}, title='{self.title}')>"


class Section(Base):
    """Model representing a section within a book."""

    __tablename__ = "sections"

    id = Column(Integer, primary_key=True, autoincrement=True)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False)
    title = Column(String(255), nullable=False)
    order_index = Column(Integer, default=0)
    notes = Column(Text, nullable=True)

    book = relationship("Book", back_populates="sections")
    recordings = relationship(
        "Recording",
        back_populates="section",
        cascade="all, delete-orphan",
        order_by="Recording.created_at"
    )

    def __repr__(self):
        return f"<Section(id={self.id}, title='{self.title}', book_id={self.book_id})>"


class Recording(Base):
    """Model representing an audio recording."""

    __tablename__ = "recordings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    section_id = Column(Integer, ForeignKey("sections.id"), nullable=False)
    file_path = Column(String(512), nullable=False)
    duration = Column(Float, nullable=True)  # Duration in seconds
    transcript = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    section = relationship("Section", back_populates="recordings")

    @property
    def book(self):
        """Get the book this recording belongs to."""
        return self.section.book if self.section else None

    def __repr__(self):
        return f"<Recording(id={self.id}, file_path='{self.file_path}')>"


class Setting(Base):
    """Model for storing application settings as key-value pairs."""

    __tablename__ = "settings"

    key = Column(String(255), primary_key=True)
    value = Column(Text, nullable=True)

    def __repr__(self):
        return f"<Setting(key='{self.key}', value='{self.value}')>"
