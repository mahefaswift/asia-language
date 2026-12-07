"""
api/routes/audio.py
Endpoint de synthèse vocale (TTS) pour la prononciation des caractères et phrases.
"""

import io
import logging
from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from gtts import gTTS

logger = logging.getLogger("asia_language.audio")

router = APIRouter(prefix="/audio", tags=["Audio"])

LANG_MAP = {
    "ja": "ja",
    "ko": "ko",
    "zh": "zh-CN",
    "zh-cn": "zh-CN",
    "zh-tw": "zh-TW",
}


@router.get("/speak", summary="Générer l'audio d'un caractère ou texte")
def speak(
    text: str = Query(..., min_length=1, max_length=500, description="Texte à synthétiser"),
    lang: str = Query("ja", description="Code langue (ja, ko, zh)"),
    slow: bool = Query(False, description="Vitesse lente"),
):
    """
    Génère un flux audio MP3 via gTTS pour la prononciation du texte fourni.
    """
    clean_text = text.strip()
    if not clean_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Le texte fourni ne peut pas être vide.",
        )

    target_lang = LANG_MAP.get(lang.lower(), lang.lower())
    try:
        mp3_fp = io.BytesIO()
        tts = gTTS(text=clean_text, lang=target_lang, slow=slow)
        tts.write_to_fp(mp3_fp)
        mp3_fp.seek(0)
        return StreamingResponse(
            mp3_fp,
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": "inline; filename=speech.mp3",
                "Cache-Control": "public, max-age=86400",
            },
        )
    except Exception as exc:
        logger.error(f"Erreur de synthèse vocale gTTS : {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur lors de la génération audio : {str(exc)}",
        )
