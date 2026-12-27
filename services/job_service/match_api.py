from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .manual import repository_for
from .repository import JobRepository
from .requirements import extract_requirements
from .scoring import score_job

router = APIRouter(prefix="/v1/jobs")


class MatchRequest(BaseModel):
    workspace_id: str = Field(min_length=1)
    job_id: str = Field(min_length=1)
    evidence: list[str] = Field(default_factory=list, max_length=100)
    role: str | None = None
    seniority: str | None = None
    work_model: str | None = None


@router.post("/match")
def match_job(payload: MatchRequest, repository: Annotated[JobRepository, Depends(repository_for)]):
    job = repository.get(workspace_id=payload.workspace_id, job_id=payload.job_id)
    if job is None:
        raise HTTPException(404, "Job not found")
    requirements = extract_requirements(job.description or "")
    if job.requirements:
        requirements.required = job.requirements
        requirements.available = True
        requirements.message = None
    result = score_job(
        requirements,
        payload.evidence,
        role=payload.role,
        seniority=payload.seniority,
        work_model=payload.work_model,
        partial=bool(job.raw_metadata.get("partial_description")),
    )
    return {"job_id": job.id, "assessment": result}


@router.get("/{job_id}/analysis")
def analyze_saved_job(
    job_id: str,
    workspace_id: str,
    repository: Annotated[JobRepository, Depends(repository_for)],
):
    job = repository.get(workspace_id=workspace_id, job_id=job_id)
    if job is None:
        raise HTTPException(404, "Job not found")
    requirements = extract_requirements(job.description or "")
    if job.requirements:
        requirements.required = job.requirements
        requirements.available = True
        requirements.message = None
    return {
        "analysis": {
            "role": job.title,
            "company": job.company,
            "location": job.location,
            "seniority": job.raw_metadata.get("seniority"),
            "responsibilities": [],
            "required_skills": requirements.required,
            "nice_to_have": requirements.preferred,
            "available": requirements.available,
            "message": requirements.message,
            "evidence": {},
        },
        "job_id": job.id,
        "job_url": str(job.source_url) if job.source_url else None,
        "published_at": job.published_at.isoformat() if job.published_at else None,
    }
