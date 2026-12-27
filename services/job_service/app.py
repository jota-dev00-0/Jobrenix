from __future__ import annotations

import os
from contextlib import asynccontextmanager
from secrets import compare_digest

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .manual import router
from .match_api import router as match_router
from .repository import JobRepository
from .resolve_api import router as resolve_router
from .search_api import router as search_router


def create_app(*, api_key: str | None = None, repository: JobRepository | None = None) -> FastAPI:
    """Build the service without loading any Jobrenix application configuration."""
    key = api_key if api_key is not None else os.environ.get("JOB_SERVICE_API_KEY", "")
    if not key.strip():
        raise RuntimeError("JOB_SERVICE_API_KEY is required")

    owned_repository = repository is None
    database_url = os.environ.get("JOB_SERVICE_DATABASE_URL")
    if repository is None and database_url:
        repository = JobRepository(database_url)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if repository is not None:
            repository.initialize()
        try:
            yield
        finally:
            if owned_repository and repository is not None:
                repository.close()

    app = FastAPI(
        lifespan=lifespan,
        title="Jobrenix Job Service",
        version="1.0.0",
        docs_url=None,
        redoc_url=None,
    )

    app.state.repository = repository
    app.state.search_sessions = {}
    app.include_router(router)
    app.include_router(match_router)
    app.include_router(resolve_router)
    app.include_router(search_router)

    @app.middleware("http")
    async def authenticate(request: Request, call_next):
        if request.url.path != "/health":
            headers = request.headers.getlist("authorization")
            expected = f"Bearer {key}".encode()
            if len(headers) != 1 or not compare_digest(headers[0].encode(), expected):
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Invalid service credential"},
                    headers={"WWW-Authenticate": "Bearer"},
                )
        return await call_next(request)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/v1/health")
    def versioned_health():
        return {"status": "ok", "api_version": "v1"}

    return app
