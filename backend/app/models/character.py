"""
models/character.py
Modèles SQLAlchemy mappés sur les tables du schéma MySQL.
"""

from datetime import datetime, date
from typing import Optional
from sqlalchemy import (
    BigInteger, SmallInteger, Integer, String, Text,
    Boolean, Enum, JSON, DateTime, Date, DECIMAL,
    ForeignKey, Index, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


# ── Languages ──────────────────────────────────────────────────────────────────
class Language(Base):
    __tablename__ = "languages"

    id:           Mapped[int]           = mapped_column(SmallInteger, primary_key=True, autoincrement=True)
    code:         Mapped[str]           = mapped_column(String(2), nullable=False, unique=True)
    name:         Mapped[str]           = mapped_column(String(50), nullable=False)
    native_name:  Mapped[str]           = mapped_column(String(50), nullable=False)
    flag_emoji:   Mapped[Optional[str]] = mapped_column(String(4))
    is_active:    Mapped[bool]          = mapped_column(Boolean, default=True)
    created_at:   Mapped[datetime]      = mapped_column(DateTime, default=datetime.utcnow)

    # Relations
    categories:  Mapped[list["CharacterCategory"]] = relationship(back_populates="language")
    characters:  Mapped[list["Character"]]         = relationship(back_populates="language")


# ── CharacterCategory ──────────────────────────────────────────────────────────
class CharacterCategory(Base):
    __tablename__ = "character_categories"

    id:            Mapped[int]           = mapped_column(SmallInteger, primary_key=True, autoincrement=True)
    language_id:   Mapped[int]           = mapped_column(SmallInteger, ForeignKey("languages.id"), nullable=False)
    code:          Mapped[str]           = mapped_column(String(30), nullable=False)
    name:          Mapped[str]           = mapped_column(String(80), nullable=False)
    description:   Mapped[Optional[str]] = mapped_column(Text)
    display_order: Mapped[int]           = mapped_column(SmallInteger, default=0)

    language:    Mapped["Language"]    = relationship(back_populates="categories")
    characters:  Mapped[list["Character"]] = relationship(back_populates="category")

    __table_args__ = (
        UniqueConstraint("language_id", "code", name="uq_cat_lang_code"),
    )


# ── Character ──────────────────────────────────────────────────────────────────
class Character(Base):
    __tablename__ = "characters"

    id:               Mapped[int]           = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    language_id:      Mapped[int]           = mapped_column(SmallInteger, ForeignKey("languages.id"), nullable=False)
    category_id:      Mapped[int]           = mapped_column(SmallInteger, ForeignKey("character_categories.id"), nullable=False)
    proficiency_id:   Mapped[Optional[int]] = mapped_column(SmallInteger, ForeignKey("proficiency_levels.id"))

    # Symbole
    symbol:            Mapped[str]           = mapped_column(String(10), nullable=False)
    unicode_codepoint: Mapped[Optional[str]] = mapped_column(String(20))

    # Translitérations
    romaji:            Mapped[Optional[str]] = mapped_column(String(50))
    romanization:      Mapped[Optional[str]] = mapped_column(String(50))
    pinyin:            Mapped[Optional[str]] = mapped_column(String(50))
    pinyin_numeric:    Mapped[Optional[str]] = mapped_column(String(50))
    ipa:               Mapped[Optional[str]] = mapped_column(String(100))
    tone:              Mapped[Optional[int]] = mapped_column(SmallInteger)

    # Sens
    meaning_native:    Mapped[Optional[str]] = mapped_column(Text)
    meaning_fr:        Mapped[Optional[str]] = mapped_column(Text)
    meaning_en:        Mapped[Optional[str]] = mapped_column(Text)
    part_of_speech:    Mapped[Optional[str]] = mapped_column(String(30))
    formality_level:   Mapped[Optional[str]] = mapped_column(
        Enum("formal", "neutral", "informal", "slang"), default="neutral"
    )

    # Médias
    audio_url:      Mapped[Optional[str]] = mapped_column(String(500))
    audio_slow_url: Mapped[Optional[str]] = mapped_column(String(500))
    image_url:      Mapped[Optional[str]] = mapped_column(String(500))

    # Ordre des traits
    stroke_order_data: Mapped[Optional[dict]] = mapped_column(JSON)
    stroke_count:      Mapped[Optional[int]]  = mapped_column(SmallInteger)
    svg_url:           Mapped[Optional[str]]  = mapped_column(String(500))

    # Relations kanji/hanzi
    traditional_form: Mapped[Optional[str]] = mapped_column(String(10))
    simplified_form:  Mapped[Optional[str]] = mapped_column(String(10))
    radical:          Mapped[Optional[str]] = mapped_column(String(10))
    radical_number:   Mapped[Optional[int]] = mapped_column(SmallInteger)

    # Méta
    frequency_rank: Mapped[Optional[int]]  = mapped_column(Integer)
    tags:           Mapped[Optional[list]] = mapped_column(JSON)
    is_published:   Mapped[bool]           = mapped_column(Boolean, default=True)
    created_at:     Mapped[datetime]       = mapped_column(DateTime, default=datetime.utcnow)
    updated_at:     Mapped[datetime]       = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relations ORM
    language:   Mapped["Language"]          = relationship(back_populates="characters")
    category:   Mapped["CharacterCategory"] = relationship(back_populates="characters")
    examples:   Mapped[list["CharacterExample"]] = relationship(back_populates="character", cascade="all, delete-orphan")
    mnemonics:  Mapped[list["Mnemonic"]]         = relationship(back_populates="character", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("language_id", "category_id", "symbol", name="uq_char_symbol"),
        Index("idx_char_language",  "language_id"),
        Index("idx_char_category",  "category_id"),
        Index("idx_char_frequency", "frequency_rank"),
    )

    def __repr__(self) -> str:
        return f"<Character(id={self.id}, symbol='{self.symbol}', lang={self.language_id})>"


# ── CharacterExample ───────────────────────────────────────────────────────────
class CharacterExample(Base):
    __tablename__ = "character_examples"

    id:             Mapped[int]           = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    character_id:   Mapped[int]           = mapped_column(BigInteger, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    original:       Mapped[str]           = mapped_column(String(500), nullable=False)
    romanization:   Mapped[Optional[str]] = mapped_column(String(500))
    translation_fr: Mapped[Optional[str]] = mapped_column(String(500))
    translation_en: Mapped[Optional[str]] = mapped_column(String(500))
    audio_url:      Mapped[Optional[str]] = mapped_column(String(500))
    difficulty:     Mapped[str]           = mapped_column(
        Enum("beginner", "intermediate", "advanced"), default="beginner"
    )
    source:    Mapped[Optional[str]] = mapped_column(String(200))
    created_at: Mapped[datetime]     = mapped_column(DateTime, default=datetime.utcnow)

    character: Mapped["Character"] = relationship(back_populates="examples")


# ── Mnemonic ───────────────────────────────────────────────────────────────────
class Mnemonic(Base):
    __tablename__ = "mnemonics"

    id:           Mapped[int]           = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    character_id: Mapped[int]           = mapped_column(BigInteger, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    user_id:      Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"))
    content:      Mapped[str]           = mapped_column(Text, nullable=False)
    language:     Mapped[str]           = mapped_column(String(2), default="fr")
    upvotes:      Mapped[int]           = mapped_column(Integer, default=0)
    created_at:   Mapped[datetime]      = mapped_column(DateTime, default=datetime.utcnow)

    character: Mapped["Character"] = relationship(back_populates="mnemonics")


# ── ProficiencyLevel ───────────────────────────────────────────────────────────
class ProficiencyLevel(Base):
    __tablename__ = "proficiency_levels"

    id:           Mapped[int]           = mapped_column(SmallInteger, primary_key=True, autoincrement=True)
    language_id:  Mapped[int]           = mapped_column(SmallInteger, ForeignKey("languages.id"), nullable=False)
    system_name:  Mapped[str]           = mapped_column(String(20), nullable=False)
    level_code:   Mapped[str]           = mapped_column(String(10), nullable=False)
    level_number: Mapped[int]           = mapped_column(SmallInteger, nullable=False)
    description:  Mapped[Optional[str]] = mapped_column(String(200))
