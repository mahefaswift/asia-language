"""
main.py
Point d'entrée de l'application FastAPI — Asia Language Learning API.
"""

from contextlib import asynccontextmanager
import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.db.database import check_database_connection
from app.api.routes import characters, auth, languages, audio, tutor

# ── Logging ────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.DEBUG if settings.APP_DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("asia_language")


# ── Lifespan (startup / shutdown) ──────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialisation au démarrage, nettoyage à l'arrêt."""
    logger.info("🚀 Démarrage de Asia Language API …")
    try:
        check_database_connection()   # vérifie la connexion MySQL au boot
    except Exception as exc:
        logger.error(f"⚠️ Base de données indisponible au démarrage : {exc}")
    logger.info(f"📚 Docs disponibles sur http://{settings.APP_HOST}:{settings.APP_PORT}/docs")
    yield
    logger.info("🛑 Arrêt de Asia Language API.")


# ── Application FastAPI ────────────────────────────────────────────────────────
app = FastAPI(
    title="🌏 Asia Language Learning API",
    description=(
        "API REST pour l'application d'apprentissage du Mandarin, Coréen et Japonais.\n\n"
        "**Fonctionnalités :**\n"
        "- Gestion des caractères (Kanji, Katakana, Hangeul, Hanzi)\n"
        "- Translitérations, audio, ordre des traits\n"
        "- Système SRS (Spaced Repetition) pour la progression\n"
        "- Authentification JWT"
    ),
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
    debug=settings.APP_DEBUG,
)


# ── Middleware CORS ────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Middleware de logging des requêtes ─────────────────────────────────────────
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    logger.info(
        f"{request.method} {request.url.path} "
        f"→ {response.status_code} ({duration_ms:.1f}ms)"
    )
    return response


# ── Gestionnaire d'erreurs global ──────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Erreur non gérée : {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Erreur interne du serveur. Consultez les logs."},
    )


# ── Inclusion des routes ───────────────────────────────────────────────────────
app.include_router(auth.router,       prefix="/api/v1")
app.include_router(languages.router,  prefix="/api/v1")
app.include_router(characters.router, prefix="/api/v1")
app.include_router(audio.router,      prefix="/api/v1")
app.include_router(tutor.router,      prefix="/api/v1")


# ── Endpoints racine ───────────────────────────────────────────────────────────
@app.get("/", tags=["Root"], summary="Bienvenue")
def root():
    return {
        "app":     "Asia Language Learning API",
        "version": "0.1.0",
        "status":  "running",
        "docs":    "/docs",
        "redoc":   "/redoc",
        "env":     settings.APP_ENV,
    }


@app.get("/health", tags=["Root"], summary="Health check")
def health_check():
    """Endpoint de santé pour les load balancers et monitoring."""
    try:
        check_database_connection()
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "database": "disconnected", "error": str(e)},
        )
