"""
schemas/tutor.py
Schémas Pydantic pour le tuteur IA conversationnel.
"""

from __future__ import annotations
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str = Field(..., description="'user', 'assistant' ou 'system'")
    content: str = Field(..., description="Contenu du message")


class TutorChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1500, description="Question ou message de l'apprenant")
    language: Optional[str] = Field(None, description="Langue cible : 'ja', 'ko', 'zh'")
    character_symbol: Optional[str] = Field(None, description="Caractère actuellement étudié (contexte)")
    history: Optional[List[ChatMessage]] = Field(default=[], description="Historique récent de conversation")
    user_level: Optional[str] = Field("beginner", description="Niveau de l'apprenant ('beginner', 'intermediate', 'advanced')")


class TutorChatResponse(BaseModel):
    reply: str = Field(..., description="Réponse rédigée par le tuteur IA (Markdown supporté)")
    language: str = Field(..., description="Langue principale de l'échange")
    pronunciation_text: Optional[str] = Field(None, description="Texte à faire prononcer par la synthèse vocale")
    suggested_questions: List[str] = Field(default=[], description="Suggestions rapides de questions pour poursuivre la conversation")
    provider: str = Field(..., description="Moteur utilisé ('gemini', 'openai', 'local_expert')")
    created_at: datetime = Field(default_factory=datetime.utcnow)
