from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from .manual import repository_for
from .models import Job
from .order import order_jobs
from .repository import JobRepository
from .requirements import extract_requirements
from .scoring import score_job
from .search import search_jobs
from .sources import build_sources

router = APIRouter(prefix="/v1/jobs")


class SearchRequest(BaseModel):
    workspace_id: str = "default"
    role: str = Field(min_length=1)
    location: str | None = None
    limit: int = Field(default=10, ge=1, le=50)
    sources: list[str] | None = None
    days: int | None = None
    hide_unknown: bool = False
    evidence: list[str] = Field(default_factory=list)


@router.post("/discover")
def discover(
    payload: SearchRequest,
    request: Request,
    repository: Annotated[JobRepository, Depends(repository_for)],
):
    providers = build_sources(
        role=payload.role,
        workspace_id=payload.workspace_id,
        location=payload.location,
        limit=payload.limit,
        selected=payload.sources,
    )
    result = search_jobs(
        repository,
        workspace_id=payload.workspace_id,
        sources=providers,
        limit=payload.limit,
        days=payload.days,
        hide_unknown=payload.hide_unknown,
    )
    jobs: list[Job] = [
        job
        for item in result["jobs"]
        if (job := repository.get(workspace_id=payload.workspace_id, job_id=item["id"])) is not None
    ]
    coverage = {
        job.id: score_job(extract_requirements(job.description or ""), payload.evidence)["coverage"]
        for job in jobs
    }
    mode = "relevance" if payload.evidence else "recent"
    ordered = order_jobs(jobs, mode=mode, coverage=coverage)
    search_id = uuid4().hex
    request.app.state.search_sessions[search_id] = {
        "workspace_id": payload.workspace_id,
        "job_ids": [job.id for job in ordered],
        "coverage": coverage,
    }
    return {
        **result,
        "search_id": search_id,
        "jobs": [job.model_dump(mode="json") for job in ordered],
        "total_found": len(ordered) + result["discarded_by_date"],
        "total_persisted": len(ordered),
        "filters": payload.model_dump(mode="json"),
    }


@router.get("/search-session/{search_id}")
def reorder_session(
    search_id: str,
    request: Request,
    workspace_id: str,
    repository: Annotated[JobRepository, Depends(repository_for)],
    mode: str = "relevance",
):
    session = request.app.state.search_sessions.get(search_id)
    if session is None or session["workspace_id"] != workspace_id:
        raise HTTPException(404, "Search not found")
    jobs = [
        repository.get(workspace_id=workspace_id, job_id=identity)
        for identity in session["job_ids"]
    ]
    ordered = order_jobs(
        [job for job in jobs if job is not None], mode=mode, coverage=session["coverage"]
    )
    return {
        "jobs": [job.model_dump(mode="json") for job in ordered],
        "search_id": search_id,
        "order": mode,
    }
