from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from core.config import load_settings
from infra.db import init_db

from .routes_applications import router as applications_router
from .routes_drafts import router as drafts_router
from .routes_exports import router as exports_router
from .routes_jobs import router as jobs_router
from .routes_profiles import router as profiles_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = load_settings()
    try:
        init_db(settings.database_url)
    except Exception as exc:
        logger.warning("Database initialization skipped: %s", exc)
    yield


app = FastAPI(title="Jobrenix", version="0.1.0", lifespan=lifespan)

@app.middleware("http")
async def require_local_origin(request: Request, call_next):
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        origins = request.headers.getlist("origin")
        expected = f"{request.url.scheme}://{request.url.netloc}"
        if origins and (len(origins) != 1 or origins[0].lower() != expected.lower()):
            return JSONResponse(status_code=403, content={"detail": "Origin not allowed"})
    return await call_next(request)


@app.middleware("http")
async def no_cache_ui(request: Request, call_next):
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/ui/"):
        response.headers["Cache-Control"] = "no-store"
    return response


app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"], www_redirect=False
)

app.include_router(profiles_router, prefix="/api")
app.include_router(jobs_router, prefix="/api")
app.include_router(drafts_router, prefix="/api")
app.include_router(applications_router, prefix="/api")
app.include_router(exports_router, prefix="/api")

_ui_dir = Path(__file__).resolve().parents[2] / "ui"
if _ui_dir.exists():
    app.mount("/ui", StaticFiles(directory=str(_ui_dir), html=True), name="ui")


@app.get("/")
def index():
    from fastapi.responses import FileResponse

    index_file = _ui_dir / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"status": "ok"}
