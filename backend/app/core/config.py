"""
core/config.py
Chargement et validation de toutes les variables d'environnement
via Pydantic Settings (validation automatique au démarrage).
"""

import os
from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache

BACKEND_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    # ── Base de données ───────────────────────────────────────────
    DB_HOST: str = Field("localhost", description="Hôte MySQL")
    DB_PORT: int = Field(3306,        description="Port MySQL")
    DB_NAME: str = Field("asia_language", description="Nom de la BDD")
    DB_USER: str = Field("root",      description="Utilisateur MySQL")
    DB_PASSWORD: str = Field("root",  description="Mot de passe MySQL")
    DB_CHARSET: str = Field("utf8mb4",description="Charset de connexion")
    DB_SSL: bool = Field(False,       description="Activer TLS/SSL pour MySQL cloud")
    DB_SSL_VERIFY: bool = Field(True, description="Vérifier le certificat SSL MySQL")

    # ── Application ───────────────────────────────────────────────
    APP_ENV: str  = Field("development", description="Environnement (development|production)")
    APP_HOST: str = Field("0.0.0.0",     description="Adresse d'écoute")
    APP_PORT: int = Field(8000,          description="Port d'écoute")
    APP_DEBUG: bool = Field(True,        description="Mode debug")

    # ── Sécurité JWT ──────────────────────────────────────────────
    SECRET_KEY: str = Field(..., description="Clé secrète JWT (OBLIGATOIRE)")
    ALGORITHM: str  = Field("HS256", description="Algorithme JWT")
    ACCESS_TOKEN_EXPIRE_MINUTES: int  = Field(30, description="Durée token d'accès (min)")
    REFRESH_TOKEN_EXPIRE_DAYS: int    = Field(7,  description="Durée refresh token (jours)")

    # ── CORS ──────────────────────────────────────────────────────
    ALLOWED_ORIGINS: str = Field(
        "http://localhost:3000,http://localhost:5173",
        description="Origines CORS séparées par virgule"
    )

    # ── IA & Tuteur ────────────────────────────────────────────────
    AI_PROVIDER: str = Field("auto", description="auto, gemini, openai, ollama, local")
    GEMINI_API_KEY: Optional[str] = Field(None, description="Clé API Google Gemini (optionnelle)")
    OPENAI_API_KEY: Optional[str] = Field(None, description="Clé API OpenAI (optionnelle)")
    OLLAMA_BASE_URL: str = Field("http://localhost:11434", description="URL Ollama si hébergé localement")

    @property
    def DATABASE_URL(self) -> str:
        """URL de connexion SQLAlchemy (format pymysql)."""
        return (
            f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
            f"?charset={self.DB_CHARSET}"
        )

    @property
    def CORS_ORIGINS(self) -> List[str]:
        """Liste des origines CORS parsées (+ domaines Vercel automatiques)."""
        origins = [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]
        for env_key in ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL"):
            host = os.environ.get(env_key, "").strip()
            if host:
                url = host if host.startswith("http") else f"https://{host}"
                if url not in origins:
                    origins.append(url)
        return origins

    @property
    def IS_PRODUCTION(self) -> bool:
        return self.APP_ENV.lower() == "production"

    class Config:
        env_file = str(BACKEND_ENV_FILE) if BACKEND_ENV_FILE.exists() else ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """
    Retourne une instance singleton de Settings.
    Le cache LRU évite de relire le fichier .env à chaque appel.
    """
    return Settings()


# Instance globale accessible via : from app.core.config import settings
settings = get_settings()
