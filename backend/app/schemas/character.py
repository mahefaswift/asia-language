"""
schemas/character.py
Schémas Pydantic pour la validation des données d'entrée/sortie
des endpoints liés aux caractères.
"""

from __future__ import annotations
from datetime import datetime
from typing import Optional, Any, List
from pydantic import BaseModel, ConfigDict, Field


# ── Language ──────────────────────────────────────────────────────────────────
class LanguageBase(BaseModel):
    code:        str = Field(..., max_length=2, examples=["ja", "ko", "zh"])
    name:        str = Field(..., max_length=50, examples=["Japonais"])
    native_name: str = Field(..., max_length=50, examples=["日本語"])
    flag_emoji:  Optional[str] = None

class LanguageOut(LanguageBase):
    model_config = ConfigDict(from_attributes=True)
    id:        int
    is_active: bool


# ── CharacterCategory ─────────────────────────────────────────────────────────
class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id:          int
    language_id: int
    code:        str
    name:        str
    description: Optional[str] = None


# ── CharacterExample ──────────────────────────────────────────────────────────
class ExampleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id:             int
    original:       str
    romanization:   Optional[str] = None
    translation_fr: Optional[str] = None
    translation_en: Optional[str] = None
    difficulty:     str


# ── Character ─────────────────────────────────────────────────────────────────
class CharacterBase(BaseModel):
    symbol:          str = Field(..., max_length=10, examples=["ア", "你", "가"])
    language_id:     int
    category_id:     int
    proficiency_id:  Optional[int] = None
    romanization:    Optional[str] = None
    romaji:          Optional[str] = None
    pinyin:          Optional[str] = None
    pinyin_numeric:  Optional[str] = None
    ipa:             Optional[str] = None
    tone:            Optional[int] = Field(None, ge=0, le=4, description="Ton mandarin 0-4")
    meaning_fr:      Optional[str] = None
    meaning_en:      Optional[str] = None
    meaning_native:  Optional[str] = None
    part_of_speech:  Optional[str] = None
    formality_level: Optional[str] = None
    stroke_count:    Optional[int] = Field(None, ge=1, le=36)
    frequency_rank:  Optional[int] = None
    tags:            Optional[List[str]] = None


class CharacterCreate(CharacterBase):
    """Payload pour créer un nouveau caractère (POST)."""
    unicode_codepoint:  Optional[str] = None
    audio_url:          Optional[str] = None
    audio_slow_url:     Optional[str] = None
    image_url:          Optional[str] = None
    stroke_order_data:  Optional[dict] = None
    svg_url:            Optional[str] = None
    traditional_form:   Optional[str] = None
    simplified_form:    Optional[str] = None
    radical:            Optional[str] = None
    radical_number:     Optional[int] = None


class CharacterUpdate(BaseModel):
    """Payload partiel pour mettre à jour un caractère (PATCH)."""
    meaning_fr:        Optional[str] = None
    meaning_en:        Optional[str] = None
    meaning_native:    Optional[str] = None
    audio_url:         Optional[str] = None
    audio_slow_url:    Optional[str] = None
    stroke_order_data: Optional[dict] = None
    stroke_count:      Optional[int] = None
    tags:              Optional[List[str]] = None
    is_published:      Optional[bool] = None


class CharacterOut(CharacterBase):
    """Réponse complète — inclut les données calculées et les relations."""
    model_config = ConfigDict(from_attributes=True)

    id:                 int
    unicode_codepoint:  Optional[str] = None
    audio_url:          Optional[str] = None
    audio_slow_url:     Optional[str] = None
    image_url:          Optional[str] = None
    stroke_order_data:  Optional[dict] = None
    stroke_count:       Optional[int] = None
    svg_url:            Optional[str] = None
    traditional_form:   Optional[str] = None
    simplified_form:    Optional[str] = None
    radical:            Optional[str] = None
    is_published:       bool
    created_at:         datetime
    updated_at:         datetime
    examples:           List[ExampleOut] = []
    language:           Optional[LanguageOut] = None
    category:           Optional[CategoryOut] = None


class CharacterListOut(BaseModel):
    """Réponse paginée pour la liste de caractères."""
    total:    int
    page:     int
    per_page: int
    pages:    int
    items:    list[CharacterOut]
