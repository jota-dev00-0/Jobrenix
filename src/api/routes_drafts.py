from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from api.routes_jobs import include_job_reference, job_reference
from infra.db.session import get_session
from services.draft_flow import (
    DraftFlowError,
    InvalidStateError,
    NotFoundError,
    generate_and_store_draft,
    get_draft_payload,
    validate_and_store_draft,
)

router = APIRouter(prefix="/drafts", tags=["drafts"])


class GenerateDraftRequest(BaseModel):
    profile_id: str
    job_id: str
    workspace_id: str = "default"


@router.post("/generate")
def generate_draft_endpoint(
    request: GenerateDraftRequest,
    db: Session = Depends(get_session),  # noqa: B008
):
    try:
        result = generate_and_store_draft(
            db,
            workspace_id=request.workspace_id,
            profile_id=request.profile_id,
            job_id=request.job_id,
        )
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InvalidStateError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except DraftFlowError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=503, detail="Database unavailable") from None

    payload = result.draft.model_dump(mode="json")
    return {
        "status": "generated",
        "draft_id": result.draft.id,
        "draft": payload,
        "validation": {
            "ok": result.validation.ok,
            "status": result.validation.status.value,
            "issues": result.validation.issues,
            "gaps": result.validation.gaps,
            "approved_skills": result.validation.approved_skills,
        },
        "analysis": result.analysis,
        "match": result.match,
        "evidence": result.evidence_used,
        "evidence_refs": result.draft.evidence_refs,
        **job_reference(db, workspace_id=request.workspace_id, job_id=request.job_id),
    }


class ValidateDraftRequest(BaseModel):
    draft_id: str
    workspace_id: str = "default"


@router.post("/validate")
def validate_draft_endpoint(
    request: ValidateDraftRequest,
    db: Session = Depends(get_session),  # noqa: B008
):
    try:
        payload = validate_and_store_draft(
            db, workspace_id=request.workspace_id, draft_id=request.draft_id
        )
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except DraftFlowError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    return {
        "status": "validated",
        **include_job_reference(db, workspace_id=request.workspace_id, payload=payload),
    }


@router.get("/{draft_id}")
def get_draft_endpoint(
    draft_id: str,
    workspace_id: str = Query(default="default"),
    db: Session = Depends(get_session),  # noqa: B008
):
    try:
        payload = get_draft_payload(db, workspace_id=workspace_id, draft_id=draft_id)
        return include_job_reference(db, workspace_id=workspace_id, payload=payload)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=503, detail="Database unavailable") from None
