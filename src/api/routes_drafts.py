from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from infra.db.session import get_session

router = APIRouter(prefix="/drafts", tags=["drafts"])


class GenerateDraftRequest(BaseModel):
    profile_id: str
    job_id: str


@router.post("/generate")
def generate_draft_endpoint(
    request: GenerateDraftRequest,
    db: Session = Depends(get_session),  # noqa: B008
):
    from infra.repositories.profile_repo import ProfileRepository

    repo = ProfileRepository(db)
    profile = repo.get_latest(workspace_id="default", profile_id=request.profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return {"status": "generated", "draft_id": "d-mock"}


class ValidateDraftRequest(BaseModel):
    draft_id: str


@router.post("/validate")
def validate_draft_endpoint(
    request: ValidateDraftRequest,
    db: Session = Depends(get_session),  # noqa: B008
):
    return {"status": "validated", "valid": True}
