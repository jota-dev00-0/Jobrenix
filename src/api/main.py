from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .routes_applications import router as applications_router
from .routes_drafts import router as drafts_router
from .routes_jobs import router as jobs_router
from .routes_profiles import router as profiles_router

app = FastAPI(title="AI Career Agent MVP", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(profiles_router, prefix="/api")
app.include_router(jobs_router, prefix="/api")
app.include_router(drafts_router, prefix="/api")
app.include_router(applications_router, prefix="/api")

_ui_dir = Path(__file__).resolve().parents[2] / "ui"
app.mount("/ui", StaticFiles(directory=str(_ui_dir), html=True), name="ui")


@app.get("/")
def index():
    from fastapi.responses import FileResponse

    return FileResponse(str(_ui_dir / "index.html"))
