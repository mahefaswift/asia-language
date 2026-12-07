"""
api/routes/tutor.py
Endpoints REST pour le Tuteur IA Conversationnel.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.tutor import TutorChatRequest, TutorChatResponse
from app.services.tutor_service import get_tutor_response, _build_default_suggestions

router = APIRouter(prefix="/tutor", tags=["Tuteur IA Conversationnel"])


@router.post("/chat", response_model=TutorChatResponse, summary="Discuter avec le tuteur IA")
async def chat_with_tutor(
    payload: TutorChatRequest,
    db: Session = Depends(get_db),
):
    """
    Échange conversationnel avec le tuteur IA pédagogique :
    - Explique la grammaire, la prononciation, le tracé des caractères.
    - Propose des exercices et corrige les erreurs.
    - Fonctionne soit via Gemini/OpenAI (si clé configurée), soit via l'expert pédagogique intégré.
    """
    return await get_tutor_response(payload, db)


@router.get("/suggestions", response_model=List[str], summary="Suggestions de questions interactives")
def get_suggestions(
    language: Optional[str] = Query(None, description="Langue cible : ja, ko, zh"),
    character_symbol: Optional[str] = Query(None, description="Symbole du caractère actif"),
):
    """
    Retourne des suggestions contextuelles de questions que l'élève peut poser en 1 clic.
    """
    target_lang = language if language in ("ja", "ko", "zh") else "ja"
    return _build_default_suggestions(target_lang, character_symbol)
