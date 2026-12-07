"""
models/user.py
Modèle SQLAlchemy pour les utilisateurs et leur progression.
"""

from datetime import datetime, date
from typing import Optional
from sqlalchemy import (
    BigInteger, SmallInteger, String, Text,
    Boolean, DateTime, Date, DECIMAL, TIMESTAMP,
    ForeignKey, UniqueConstraint, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class User(Base):
    __tablename__ = "users"

    id:              Mapped[int]           = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    username:        Mapped[str]           = mapped_column(String(50), nullable=False, unique=True)
    email:           Mapped[str]           = mapped_column(String(255), nullable=False, unique=True)
    password_hash:   Mapped[str]           = mapped_column(String(255), nullable=False)
    display_name:    Mapped[Optional[str]] = mapped_column(String(100))
    avatar_url:      Mapped[Optional[str]] = mapped_column(String(500))
    native_language: Mapped[str]           = mapped_column(String(2), default="fr")
    timezone:        Mapped[str]           = mapped_column(String(50), default="UTC")
    is_active:       Mapped[bool]          = mapped_column(Boolean, default=True)
    is_verified:     Mapped[bool]          = mapped_column(Boolean, default=False)
    last_login_at:   Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at:      Mapped[datetime]      = mapped_column(DateTime, default=datetime.utcnow)
    updated_at:      Mapped[datetime]      = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relations
    user_languages: Mapped[list["UserLanguage"]]         = relationship(back_populates="user", cascade="all, delete-orphan")
    progress:       Mapped[list["UserCharacterProgress"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    sessions:       Mapped[list["ReviewSession"]]         = relationship(back_populates="user", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User(id={self.id}, username='{self.username}')>"


class UserLanguage(Base):
    __tablename__ = "user_languages"

    id:            Mapped[int]           = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id:       Mapped[int]           = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    language_id:   Mapped[int]           = mapped_column(SmallInteger, ForeignKey("languages.id"), nullable=False)
    current_level: Mapped[Optional[str]] = mapped_column(String(10))
    started_at:    Mapped[date]          = mapped_column(Date, default=date.today)
    is_primary:    Mapped[bool]          = mapped_column(Boolean, default=False)

    user: Mapped["User"] = relationship(back_populates="user_languages")

    __table_args__ = (
        UniqueConstraint("user_id", "language_id", name="uq_user_lang"),
    )


class UserCharacterProgress(Base):
    __tablename__ = "user_character_progress"

    id:              Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id:         Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    character_id:    Mapped[int] = mapped_column(BigInteger, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)

    # Statistiques brutes
    times_seen:      Mapped[int] = mapped_column(SmallInteger, default=0)
    times_correct:   Mapped[int] = mapped_column(SmallInteger, default=0)
    times_incorrect: Mapped[int] = mapped_column(SmallInteger, default=0)
    streak_current:  Mapped[int] = mapped_column(SmallInteger, default=0)
    streak_best:     Mapped[int] = mapped_column(SmallInteger, default=0)

    # SRS — compatibilité SM-2
    srs_level:       Mapped[int]   = mapped_column(SmallInteger, default=0)
    ease_factor:     Mapped[float] = mapped_column(DECIMAL(4, 2), default=2.50)
    interval_days:   Mapped[int]   = mapped_column(SmallInteger, default=1)
    next_review_at:  Mapped[Optional[datetime]] = mapped_column(DateTime)
    last_reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

    # Scores par compétence
    recognition_score: Mapped[Optional[int]] = mapped_column(SmallInteger)
    writing_score:     Mapped[Optional[int]] = mapped_column(SmallInteger)
    audio_score:       Mapped[Optional[int]] = mapped_column(SmallInteger)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="progress")

    __table_args__ = (
        UniqueConstraint("user_id", "character_id", name="uq_progress"),
        Index("idx_progress_next_review", "user_id", "next_review_at"),
    )


class ReviewSession(Base):
    __tablename__ = "review_sessions"

    id:             Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id:        Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    language_id:    Mapped[int] = mapped_column(SmallInteger, ForeignKey("languages.id"), nullable=False)
    session_type:   Mapped[str] = mapped_column(
        String(20), default="flashcard"
    )
    started_at:     Mapped[datetime]      = mapped_column(DateTime, default=datetime.utcnow)
    ended_at:       Mapped[Optional[datetime]] = mapped_column(DateTime)
    duration_sec:   Mapped[Optional[int]] = mapped_column(SmallInteger)
    cards_reviewed: Mapped[int]           = mapped_column(SmallInteger, default=0)
    cards_correct:  Mapped[int]           = mapped_column(SmallInteger, default=0)
    xp_earned:      Mapped[int]           = mapped_column(SmallInteger, default=0)

    user: Mapped["User"] = relationship(back_populates="sessions")
