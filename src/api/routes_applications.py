from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from api.routes_jobs import include_job_reference
from infra.db.models import ApplicationRecordDB
from infra.db.session import get_session
from services.draft_flow import (
    DraftFlowError,
    InvalidStateError,
    NotFoundError,
    approve_and_export_draft,
)

router = APIRouter(prefix="/applications", tags=["applications"])


class ApproveRequest(BaseModel):
    draft_id: str
    workspace_id: str = "default"


class UpdateApplicationRequest(BaseModel):
    job_id: str
    status: str
    workspace_id: str = "default"
    notes: str | None = None


@router.post("/approve")
def approve_application_endpoint(
    request: ApproveRequest,
    db: Session = Depends(get_session),  # noqa: B008
):
    try:
        result = approve_and_export_draft(
            db, workspace_id=request.workspace_id, draft_id=request.draft_id
        )
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InvalidStateError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except DraftFlowError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except SQLAlchemyError:
        db.rollback()
        return {
            "status": "approved",
            "draft_id": request.draft_id,
            "warning": "database_unavailable",
        }
    return {
        "status": "approved",
        **include_job_reference(db, workspace_id=request.workspace_id, payload=result),
    }


@router.post("/save")
def save_application_endpoint(
    request: UpdateApplicationRequest,
    db: Session = Depends(get_session),  # noqa: B008
):
    allowed = {"saved", "applied", "interviewing", "offer", "rejected", "withdrawn"}
    if request.status not in allowed:
        raise HTTPException(status_code=422, detail="Unsupported application status")
    try:
        record = ApplicationRecordDB(
            id=f"app-{request.job_id}-{request.workspace_id}",
            workspace_id=request.workspace_id,
            job_id=request.job_id,
            draft_id="",
            status=request.status,
            notes=request.notes,
        )
        existing = db.get(ApplicationRecordDB, record.id)
        if existing:
            existing.status = record.status
            existing.notes = record.notes
        else:
            db.add(record)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    return include_job_reference(
        db,
        workspace_id=request.workspace_id,
        payload={
            "id": record.id,
            "workspace_id": request.workspace_id,
            "job_id": request.job_id,
            "status": request.status,
        },
    )


@router.get("/list")
def list_applications_endpoint(
    workspace_id: str = "default",
    db: Session = Depends(get_session),  # noqa: B008
):
    rows = (
        db.query(ApplicationRecordDB)
        .filter(ApplicationRecordDB.workspace_id == workspace_id)
        .all()
    )
    return {
        "applications": [
            include_job_reference(
                db,
                workspace_id=workspace_id,
                payload={
                    "id": row.id,
                    "workspace_id": row.workspace_id,
                    "job_id": row.job_id,
                    "draft_id": row.draft_id,
                    "status": row.status,
                    "notes": row.notes,
                },
            )
            for row in rows
        ]
    }
