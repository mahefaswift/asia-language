"""Point d'entrée Serverless Vercel pour l'API FastAPI."""

from pathlib import Path
import sys
import traceback

from fastapi import FastAPI
from fastapi.responses import JSONResponse

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


def _load_app() -> FastAPI:
    try:
        from app.main import app as main_app
        return main_app
    except Exception as exc:
        traceback.print_exc()
        error_info: dict = {
            "status": "startup_error",
            "error_type": type(exc).__name__,
        }
        if hasattr(exc, "errors") and callable(exc.errors):
            error_info["missing_or_invalid_fields"] = [
                ".".join(str(part) for part in err.get("loc", []))
                for err in exc.errors()
            ]
        elif isinstance(exc, ImportError):
            error_info["detail"] = str(exc)

        fallback_app = FastAPI()

        @fallback_app.api_route(
            "/{path:path}",
            methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        )
        def startup_error(path: str = ""):
            return JSONResponse(status_code=503, content=error_info)

        return fallback_app


app = _load_app()
