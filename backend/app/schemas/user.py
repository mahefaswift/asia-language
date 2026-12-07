"""
schemas/user.py
Schémas Pydantic pour l'authentification et la gestion des utilisateurs.
"""

from __future__ import annotations
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator
import re


# ── Auth ──────────────────────────────────────────────────────────────────────
class UserRegister(BaseModel):
    """Payload d'inscription."""
    username:  str      = Field(..., min_length=3, max_length=50, examples=["tanaka_hiro"])
    email:     EmailStr = Field(..., examples=["user@example.com"])
    password:  str      = Field(..., min_length=8, max_length=100, examples=["MotDePasseF0rt!"])
    display_name:     Optional[str] = Field(None, max_length=100)
    native_language:  str = Field("fr", max_length=2, examples=["fr", "en"])

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        """Le mot de passe doit contenir au moins une majuscule et un chiffre."""
        if not re.search(r"[A-Z]", v):
            raise ValueError("Le mot de passe doit contenir au moins une majuscule.")
        if not re.search(r"\d", v):
            raise ValueError("Le mot de passe doit contenir au moins un chiffre.")
        return v

    @field_validator("username")
    @classmethod
    def username_alphanumeric(cls, v: str) -> str:
        if not re.match(r"^[a-zA-Z0-9_-]+$", v):
            raise ValueError("Le nom d'utilisateur ne peut contenir que des lettres, chiffres, _ et -")
        return v


class UserLogin(BaseModel):
    """Payload de connexion."""
    email:    EmailStr = Field(..., examples=["user@example.com"])
    password: str      = Field(..., min_length=1)


class TokenOut(BaseModel):
    """Réponse après authentification réussie."""
    access_token:  str
    refresh_token: str
    token_type:    str = "bearer"
    expires_in:    int  # secondes


class TokenRefreshIn(BaseModel):
    """Payload pour rafraîchir le token d'accès."""
    refresh_token: str


# ── User ──────────────────────────────────────────────────────────────────────
class UserOut(BaseModel):
    """Profil utilisateur public (sans mot de passe)."""
    model_config = ConfigDict(from_attributes=True)

    id:              int
    username:        str
    email:           str
    display_name:    Optional[str] = None
    avatar_url:      Optional[str] = None
    native_language: str
    timezone:        str
    is_active:       bool
    is_verified:     bool
    created_at:      datetime


class UserUpdate(BaseModel):
    """Mise à jour partielle du profil utilisateur (PATCH)."""
    display_name:    Optional[str] = Field(None, max_length=100)
    avatar_url:      Optional[str] = Field(None, max_length=500)
    native_language: Optional[str] = Field(None, max_length=2)
    timezone:        Optional[str] = Field(None, max_length=50)


# ── Progression ───────────────────────────────────────────────────────────────
class ProgressOut(BaseModel):
    """Progression SRS d'un utilisateur pour un caractère."""
    model_config = ConfigDict(from_attributes=True)

    character_id:    int
    srs_level:       int
    times_seen:      int
    times_correct:   int
    times_incorrect: int
    streak_current:  int
    streak_best:     int
    ease_factor:     float
    interval_days:   int
    next_review_at:  Optional[datetime] = None
    last_reviewed_at: Optional[datetime] = None
    recognition_score: Optional[int] = None
    writing_score:     Optional[int] = None
    audio_score:       Optional[int] = None
