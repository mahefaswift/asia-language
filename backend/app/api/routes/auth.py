"""
api/routes/auth.py
Endpoints d'authentification : inscription, connexion, refresh token, profil.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User
from app.schemas.user import UserRegister, UserLogin, TokenOut, TokenRefreshIn, UserOut
from app.core.security import (
    hash_password, verify_password,
    create_access_token, create_refresh_token, decode_token
)
from app.core.config import settings

router = APIRouter(prefix="/auth", tags=["Authentification"])


# ── POST /auth/register ────────────────────────────────────────────────────────
@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un compte",
)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    """
    Crée un nouveau compte utilisateur.
    - Vérifie l'unicité de l'email et du nom d'utilisateur.
    - Hache le mot de passe avec bcrypt.
    """
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Un compte avec cet email existe déjà."
        )
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ce nom d'utilisateur est déjà pris."
        )

    user = User(
        username=payload.username,
        email=payload.email,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name,
        native_language=payload.native_language,
    )
    db.add(user)
    db.flush()
    db.refresh(user)
    return user


# ── POST /auth/login ───────────────────────────────────────────────────────────
@router.post("/login", response_model=TokenOut, summary="Se connecter")
def login(payload: UserLogin, db: Session = Depends(get_db)):
    """
    Authentifie l'utilisateur et retourne une paire access/refresh token JWT.
    """
    user = db.query(User).filter(User.email == payload.email).first()

    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou mot de passe incorrect.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Compte désactivé. Contactez le support."
        )

    access_token  = create_access_token(user.id, user.username)
    refresh_token = create_refresh_token(user.id)

    return TokenOut(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


# ── POST /auth/refresh ─────────────────────────────────────────────────────────
@router.post("/refresh", response_model=TokenOut, summary="Rafraîchir le token")
def refresh_token(payload: TokenRefreshIn, db: Session = Depends(get_db)):
    """
    Échange un refresh token valide contre une nouvelle paire de tokens.
    """
    data = decode_token(payload.refresh_token)
    if not data or data.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token invalide ou expiré."
        )

    user_id = int(data["sub"])
    user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")

    return TokenOut(
        access_token=create_access_token(user.id, user.username),
        refresh_token=create_refresh_token(user.id),
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


# ── GET /auth/me ───────────────────────────────────────────────────────────────
@router.get("/me", response_model=UserOut, summary="Profil de l'utilisateur connecté")
def get_me(
    db: Session = Depends(get_db),
    # À remplacer par la vraie dépendance JWT dans la prochaine étape
    # current_user: User = Depends(get_current_user),
):
    """
    Retourne le profil de l'utilisateur connecté.
    ⚠️  Pour le MVP : remplacez ce stub par la vraie injection JWT.
    """
    # Stub — retourne le premier utilisateur pour les tests
    user = db.query(User).filter(User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=404, detail="Aucun utilisateur trouvé.")
    return user
