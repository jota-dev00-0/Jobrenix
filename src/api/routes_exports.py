from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse, PlainTextResponse, Response
from sqlalchemy.orm import Session

from core.config import load_settings
from infra.db.session import get_session
from infra.repositories.draft_repo import DraftRepository
from services.exporters.service import render_export_preview

router = APIRouter(prefix="/exports", tags=["exports"])

MEDIA_TYPES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "md": "text/markdown; charset=utf-8",
}


def _export_path(db: Session, *, draft_id: str, fmt: str, workspace_id: str) -> Path:
    artifacts = DraftRepository(db).list_exports(draft_id=draft_id, workspace_id=workspace_id)
    artifact = next((item for item in artifacts if item.format == fmt), None)
    if artifact is None:
        raise HTTPException(status_code=404, detail=f"No {fmt} export for draft {draft_id}")
    path = Path(artifact.path).resolve()
    base = load_settings().workspace_root.resolve()
    if not path.is_relative_to(base) or not path.is_file():
        raise HTTPException(status_code=404, detail="Export file not found")
    return path


@router.get("/{draft_id}/preview")
def preview_export_endpoint(
    draft_id: str,
    fmt: str = Query(default="pdf", pattern="^(pdf|docx|md)$"),
    workspace_id: str = "default",
    db: Session = Depends(get_session),  # noqa: B008
):
    path = _export_path(db, draft_id=draft_id, fmt=fmt, workspace_id=workspace_id)
    if fmt == "md":
        return PlainTextResponse(path.read_text(encoding="utf-8"))
    try:
        content = render_export_preview(path, fmt)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Preview generation failed: {exc}") from exc
    return Response(content=content, media_type="application/pdf" if fmt == "pdf" else "image/png")


@router.get("/{draft_id}/download")
def download_export_endpoint(
    draft_id: str,
    fmt: str = Query(default="pdf", pattern="^(pdf|docx|md)$"),
    workspace_id: str = "default",
    db: Session = Depends(get_session),  # noqa: B008
):
    path = _export_path(db, draft_id=draft_id, fmt=fmt, workspace_id=workspace_id)
    return FileResponse(path, media_type=MEDIA_TYPES[fmt], filename=path.name)
