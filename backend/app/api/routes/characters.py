"""
api/routes/characters.py
Endpoints REST pour la gestion des caractères multilingues.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_

from app.db.database import get_db
from app.models.character import Character, Language, CharacterCategory
from app.schemas.character import (
    CharacterOut, CharacterCreate, CharacterUpdate, CharacterListOut
)

router = APIRouter(prefix="/characters", tags=["Caractères"])


# ── GET /characters ────────────────────────────────────────────────────────────
@router.get("/", response_model=CharacterListOut, summary="Lister les caractères")
def list_characters(
    language:  Optional[str] = Query(None, description="Filtrer par code langue : ja, ko, zh"),
    category:  Optional[str] = Query(None, description="Filtrer par catégorie : katakana, hangeul…"),
    search:    Optional[str] = Query(None, description="Recherche dans les sens et translitérations"),
    page:      int           = Query(1,  ge=1,   description="Numéro de page"),
    per_page:  int           = Query(20, ge=1, le=100, description="Résultats par page"),
    db: Session = Depends(get_db),
):
    """
    Retourne la liste paginée des caractères avec filtres optionnels.
    """
    query = (
        db.query(Character)
        .options(
            joinedload(Character.language),
            joinedload(Character.category),
            joinedload(Character.examples),
        )
        .filter(Character.is_published == True)
    )

    # Filtres
    if language:
        lang_obj = db.query(Language).filter(Language.code == language).first()
        if not lang_obj:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Langue '{language}' non trouvée."
            )
        query = query.filter(Character.language_id == lang_obj.id)

    if category:
        cat_obj = db.query(CharacterCategory).filter(
            CharacterCategory.code == category
        ).first()
        if not cat_obj:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Catégorie '{category}' non trouvée."
            )
        query = query.filter(Character.category_id == cat_obj.id)

    if search:
        term = f"%{search}%"
        query = query.filter(
            or_(
                Character.symbol.ilike(term),
                Character.romaji.ilike(term),
                Character.pinyin.ilike(term),
                Character.romanization.ilike(term),
                Character.meaning_fr.ilike(term),
                Character.meaning_en.ilike(term),
            )
        )

    total = query.count()
    pages = max(1, -(-total // per_page))  # arrondi supérieur
    from sqlalchemy import case

    items = (
        query
        .order_by(
            case((Character.frequency_rank.is_(None), 1), else_=0),  # NULLs en dernier
            Character.frequency_rank.asc(),
            Character.id.asc(),
        )
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    return CharacterListOut(
        total=total,
        page=page,
        per_page=per_page,
        pages=pages,
        items=items,
    )


# ── GET /characters/{id} ───────────────────────────────────────────────────────
@router.get("/{character_id}", response_model=CharacterOut, summary="Détail d'un caractère")
def get_character(
    character_id: int,
    db: Session = Depends(get_db),
):
    """Retourne les données complètes d'un caractère, ses exemples et sa catégorie."""
    char = (
        db.query(Character)
        .options(
            joinedload(Character.language),
            joinedload(Character.category),
            joinedload(Character.examples),
            joinedload(Character.mnemonics),
        )
        .filter(Character.id == character_id)
        .first()
    )
    if not char:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Caractère #{character_id} non trouvé."
        )
    return char


# ── POST /characters ───────────────────────────────────────────────────────────
@router.post(
    "/",
    response_model=CharacterOut,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un caractère",
)
def create_character(
    payload: CharacterCreate,
    db: Session = Depends(get_db),
):
    """Insère un nouveau caractère dans la base de données."""
    # Vérifier les doublons
    existing = db.query(Character).filter(
        Character.language_id == payload.language_id,
        Character.category_id == payload.category_id,
        Character.symbol      == payload.symbol,
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Le caractère '{payload.symbol}' existe déjà pour cette langue/catégorie."
        )

    char = Character(**payload.model_dump())
    db.add(char)
    db.flush()   # obtenir l'ID avant le commit
    db.refresh(char)
    return char


# ── PATCH /characters/{id} ────────────────────────────────────────────────────
@router.patch("/{character_id}", response_model=CharacterOut, summary="Mettre à jour un caractère")
def update_character(
    character_id: int,
    payload: CharacterUpdate,
    db: Session = Depends(get_db),
):
    """Mise à jour partielle d'un caractère (seuls les champs fournis sont modifiés)."""
    char = db.query(Character).filter(Character.id == character_id).first()
    if not char:
        raise HTTPException(status_code=404, detail="Caractère non trouvé.")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(char, field, value)

    db.flush()
    db.refresh(char)
    return char


# ── DELETE /characters/{id} ───────────────────────────────────────────────────
@router.delete(
    "/{character_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Supprimer un caractère",
)
def delete_character(
    character_id: int,
    db: Session = Depends(get_db),
):
    """Supprime définitivement un caractère et ses données associées."""
    char = db.query(Character).filter(Character.id == character_id).first()
    if not char:
        raise HTTPException(status_code=404, detail="Caractère non trouvé.")
    db.delete(char)


# ── GET /characters/language/{code} ───────────────────────────────────────────
@router.get(
    "/language/{lang_code}",
    response_model=CharacterListOut,
    summary="Caractères par langue",
)
def get_by_language(
    lang_code: str,
    page:     int = Query(1,  ge=1),
    per_page: int = Query(30, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Raccourci pour lister les caractères d'une langue spécifique."""
    return list_characters(language=lang_code, category=None, search=None,
                           page=page, per_page=per_page, db=db)
