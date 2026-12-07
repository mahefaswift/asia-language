"""
db/database.py
Connexion SQLAlchemy à MySQL — moteur, session et base déclarative.
"""

import os
import ssl
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy.pool import NullPool, QueuePool
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

# ── Arguments SSL optionnels (requis par la plupart des MySQL cloud) ───────────
_connect_args: dict = {}
if settings.DB_SSL:
    ssl_ctx = ssl.create_default_context()
    if not settings.DB_SSL_VERIFY:
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE
    _connect_args["ssl"] = ssl_ctx

# ── Moteur SQLAlchemy ──────────────────────────────────────────────────────────
# En environnement serverless (Vercel), NullPool évite de conserver des connexions
# ouvertes entre deux invocations figées.
_is_serverless = bool(os.environ.get("VERCEL"))
_engine_kwargs: dict = {
    "connect_args": _connect_args,
    "echo": settings.APP_DEBUG,
}
if _is_serverless:
    _engine_kwargs["poolclass"] = NullPool
else:
    _engine_kwargs.update(
        poolclass=QueuePool,
        pool_size=5,            # connexions permanentes dans le pool
        max_overflow=10,        # connexions supplémentaires autorisées en pic
        pool_timeout=30,        # secondes d'attente avant erreur "pool épuisé"
        pool_recycle=1800,      # recycler les connexions toutes les 30 min (évite les timeouts MySQL)
        pool_pre_ping=True,     # tester la connexion avant chaque utilisation (reconnexion auto)
    )

engine = create_engine(settings.DATABASE_URL, **_engine_kwargs)

# ── Forcer utf8mb4 sur chaque nouvelle connexion ───────────────────────────────
@event.listens_for(engine, "connect")
def set_charset(dbapi_connection, connection_record):
    """Garantit l'encodage utf8mb4 pour les caractères CJK et emojis."""
    cursor = dbapi_connection.cursor()
    cursor.execute("SET NAMES utf8mb4 COLLATE utf8mb4_unicode_ci")
    cursor.execute("SET time_zone = '+00:00'")  # UTC pour toutes les sessions
    cursor.close()


# ── Fabrique de sessions ───────────────────────────────────────────────────────
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,   # transactions manuelles (commit/rollback explicites)
    autoflush=False,    # ne pas flusher automatiquement (contrôle fin)
    expire_on_commit=True,
)

# ── Base déclarative pour les modèles ORM ─────────────────────────────────────
class Base(DeclarativeBase):
    """Classe de base pour tous les modèles SQLAlchemy."""
    pass


# ── Dépendance FastAPI — injecteur de session ──────────────────────────────────
def get_db():
    """
    Générateur de session de base de données.

    Usage dans une route FastAPI :
        def my_route(db: Session = Depends(get_db)):
            ...

    La session est automatiquement fermée après chaque requête,
    même en cas d'exception (bloc finally).
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


# ── Test de connexion (lancé au démarrage) ─────────────────────────────────────
def check_database_connection() -> bool:
    """
    Vérifie que la connexion MySQL est opérationnelle.
    Appelé dans le lifespan de l'application.
    Retourne True si OK, lève une exception sinon.
    """
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1 AS heartbeat"))
            row = result.fetchone()
            if row and row[0] == 1:
                logger.info(
                    f"✅ Connexion MySQL établie → "
                    f"{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
                )
                return True
    except Exception as exc:
        logger.critical(f"❌ Impossible de se connecter à MySQL : {exc}")
        raise
    return False
