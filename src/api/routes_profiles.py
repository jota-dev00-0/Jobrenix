from __future__ import annotations

import logging
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from core.config import load_settings
from core.workspace import WorkspaceContext, resolve_workspace
from domain.enums import EvidenceSourceType
from domain.models import CandidateEvidence
from infra.db.session import get_session
from infra.repositories.profile_repo import ProfileRepository
from services.profile_extractor import extract_profile
from services.profile_import import import_resume

router = APIRouter(prefix="/profiles", tags=["profiles"])
logger = logging.getLogger(__name__)


def _workspace() -> WorkspaceContext:
    return resolve_workspace(load_settings().workspace_root)


def _build_evidence(
    *,
    workspace_id: str,
    profile_version: int,
    source_ref: str,
    profile_payload: dict[str, Any],
) -> list[CandidateEvidence]:
    evidence: list[CandidateEvidence] = []
    contact = profile_payload.get("contact") or {}
    for field, value in contact.items():
        if value:
            evidence.append(
                CandidateEvidence(
                    id=str(uuid4()),
                    workspace_id=workspace_id,
                    profile_version=profile_version,
                    claim=f"contact.{field}: {value}",
                    source_type=EvidenceSourceType.RESUME,
                    source_ref=source_ref,
                    verified=True,
                )
            )
    for key in (
        "summary",
        "skills",
        "experiences",
        "education",
        "projects",
        "languages",
        "certifications",
    ):
        value = profile_payload.get(key)
        if not value:
            continue
        if isinstance(value, list):
            for item in value[:25]:
                claim = item if isinstance(item, str) else str(item)
                evidence.append(
                    CandidateEvidence(
                        id=str(uuid4()),
                        workspace_id=workspace_id,
                        profile_version=profile_version,
                        claim=f"{key}: {claim}",
                        source_type=EvidenceSourceType.RESUME,
                        source_ref=source_ref,
                        verified=True,
                    )
                )
        else:
            evidence.append(
                CandidateEvidence(
                    id=str(uuid4()),
                    workspace_id=workspace_id,
                    profile_version=profile_version,
                    claim=f"{key}: {value}",
                    source_type=EvidenceSourceType.RESUME,
                    source_ref=source_ref,
                    verified=True,
                )
            )
    return evidence


@router.post("/import")
async def import_profile_endpoint(
    file: UploadFile = File(...),  # noqa: B008
    workspace_id: str = "default",
    profile_id: str | None = None,
    db: Session = Depends(get_session),  # noqa: B008
):
    workspace = _workspace()
    try:
        filename = Path(file.filename or "upload.bin").name
        max_bytes = load_settings().upload_max_bytes
        content = await file.read(max_bytes + 1)
        if len(content) > max_bytes:
            raise HTTPException(status_code=400, detail="File exceeds maximum upload size")
        source_path = workspace.uploads_dir / f"{uuid4().hex}_{filename}"
        source_path.write_bytes(content)
        content_type = file.content_type
        imported = import_resume(
            workspace=workspace,
            source_path=source_path,
            content_type=content_type,
            max_bytes=load_settings().upload_max_bytes,
        )
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    resolved_profile_id = profile_id or f"profile-{uuid4().hex[:12]}"
    profile = extract_profile(
        profile_id=resolved_profile_id,
        workspace_id=workspace_id,
        text=imported.text,
    )
    evidence = _build_evidence(
        workspace_id=workspace_id,
        profile_version=1,
        source_ref=str(imported.path),
        profile_payload=profile.model_dump(mode="json"),
    )

    persisted = False
    stored_profile = profile
    stored_evidence_count = 0
    persistence_error = None
    try:
        repo = ProfileRepository(db)
        stored_profile = repo.save_profile(profile, confirmed=False)
        for item in evidence:
            item.profile_version = stored_profile.version
            repo.save_evidence(item)
            stored_evidence_count += 1
        db.commit()
        persisted = True
    except Exception as exc:
        db.rollback()
        persistence_error = str(exc)
        logger.warning("Profile import extracted but not persisted: %s", exc)

    return {
        "status": "imported",
        "workspace_id": workspace_id,
        "profile": stored_profile.model_dump(mode="json"),
        "evidence_count": stored_evidence_count if persisted else len(evidence),
        "evidence_preview": [e.model_dump(mode="json") for e in evidence[:10]],
        "source_path": str(imported.path),
        "persisted": persisted,
        "persistence_error": persistence_error,
    }


@router.post("/{profile_id}/confirm")
def confirm_profile_endpoint(
    profile_id: str,
    workspace_id: str = "default",
    db: Session = Depends(get_session),  # noqa: B008
):
    try:
        repo = ProfileRepository(db)
        profile = repo.confirm_profile(workspace_id=workspace_id, profile_id=profile_id)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e)) from e
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return {
        "status": "confirmed",
        "workspace_id": workspace_id,
        "profile": profile.model_dump(mode="json"),
    }


@router.get("/{profile_id}")
def get_profile_endpoint(
    profile_id: str,
    workspace_id: str = "default",
    db: Session = Depends(get_session),  # noqa: B008
):
    try:
        repo = ProfileRepository(db)
        profile = repo.get_latest(workspace_id=workspace_id, profile_id=profile_id)
        if profile is None:
            raise HTTPException(status_code=404, detail="Profile not found")
        evidence = repo.list_evidence(workspace_id=workspace_id, profile_version=profile.version)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return {
        "profile": profile.model_dump(mode="json"),
        "evidence": [e.model_dump(mode="json") for e in evidence],
    }
