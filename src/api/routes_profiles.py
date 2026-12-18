from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from core.config import load_settings
from core.workspace import resolve_workspace
from infra.db.session import get_session
from services.profile_import import import_resume

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.post("/import")
def import_profile_endpoint(
    file_path: str,
    db: Session = Depends(get_session),  # noqa: B008
):
    try:
        workspace = resolve_workspace(load_settings().workspace_root)
        import_resume(workspace=workspace, source_path=file_path)
        return {"status": "imported"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e