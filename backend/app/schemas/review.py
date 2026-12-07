"""
schemas/review.py
Schémas Pydantic pour le système de révision SRS.
"""

from __future__ import annotations
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, Field


class ReviewCardOut(BaseModel):
    """Un caractère à réviser — données envoyées au frontend."""
    model_config = ConfigDict(from_attributes=True)

    id:             int
    symbol:         str
    language_code:  str
    language_name:  str
    category_name:  str
    romaji:         Optional[str] = None
    pinyin:         Optional[str] = None
    pinyin_numeric: Optional[str] = None
    romanization:   Optional[str] = None
    ipa:            Optional[str] = None
    tone:           Optional[int] = None
    meaning_fr:     Optional[str] = None
    meaning_en:     Optional[str] = None
    meaning_native: Optional[str] = None
    stroke_count:   Optional[int] = None
    stroke_order_data: Optional[dict] = None
    audio_url:      Optional[str] = None
    srs_level:      int = 0
    times_seen:     int = 0


class ReviewSessionStart(BaseModel):
    """Réponse au démarrage d'une session de révision."""
    session_id:     int
    language_code:  str
    cards:          List[ReviewCardOut]
    total_cards:    int
    new_cards:      int
    due_cards:      int


class AnswerIn(BaseModel):
    """Payload d'une réponse utilisateur."""
    session_id:   int
    character_id: int
    quality:      int = Field(
        ..., ge=0, le=3,
        description="Qualité de la réponse : 0=oublié, 1=difficile, 2=correct, 3=facile"
    )
    response_time_ms: Optional[int] = Field(None, description="Temps de réponse en ms")


class AnswerOut(BaseModel):
    """Résultat après avoir soumis une réponse."""
    character_id:  int
    quality:       int
    new_srs_level: int
    interval_days: int
    next_review_at: datetime
    xp_earned:     int
    is_correct:    bool


class SessionSummaryOut(BaseModel):
    """Résumé de fin de session."""
    session_id:     int
    duration_sec:   int
    cards_reviewed: int
    cards_correct:  int
    accuracy_pct:   float
    xp_earned:      int
    new_mastered:   int   # caractères passés au niveau SRS max
    streak_info:    Optional[str] = None
