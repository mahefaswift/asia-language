"""
api/routes/languages.py
Endpoints pour la gestion des langues et catégories disponibles.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.character import Language, CharacterCategory
from app.schemas.character import LanguageOut, CategoryOut

router = APIRouter(prefix="/languages", tags=["Langues"])


@router.get("/", response_model=list[LanguageOut], summary="Lister toutes les langues")
def list_languages(db: Session = Depends(get_db)):
    """Retourne les langues actives supportées par l'application."""
    return db.query(Language).filter(Language.is_active == True).all()


@router.get("/{lang_code}", response_model=LanguageOut, summary="Détail d'une langue")
def get_language(lang_code: str, db: Session = Depends(get_db)):
    lang = db.query(Language).filter(Language.code == lang_code).first()
    if not lang:
        raise HTTPException(status_code=404, detail=f"Langue '{lang_code}' introuvable.")
    return lang


@router.get(
    "/{lang_code}/categories",
    response_model=list[CategoryOut],
    summary="Catégories d'une langue",
)
def get_categories(lang_code: str, db: Session = Depends(get_db)):
    """Retourne les systèmes d'écriture disponibles pour une langue donnée."""
    lang = db.query(Language).filter(Language.code == lang_code).first()
    if not lang:
        raise HTTPException(status_code=404, detail=f"Langue '{lang_code}' introuvable.")
    return (
        db.query(CharacterCategory)
        .filter(CharacterCategory.language_id == lang.id)
        .order_by(CharacterCategory.display_order)
        .all()
    )
