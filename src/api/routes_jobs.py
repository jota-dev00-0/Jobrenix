from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from infra.db.session import get_session
from infra.llm.provider import MockLLMProvider
from infra.repositories.job_repo import JobRepository
from services.job_analyzer import analyze_job

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/list")
def list_jobs_endpoint(
    workspace_id: str = "default",
    status: str | None = None,
    db: Session = Depends(get_session),  # noqa: B008
):
    repo = JobRepository(db)
    jobs = repo.list_jobs(workspace_id=workspace_id, status=status)
    return {"jobs": jobs}


@router.get("/search")
def search_jobs_endpoint(
    title: str | None = None,
    location: str | None = None,
    workspace_id: str = "default",
    db: Session = Depends(get_session),  # noqa: B008
):
    repo = JobRepository(db)
    jobs = repo.list_jobs(workspace_id=workspace_id)
    filtered = []
    for job in jobs:
        if title and title.lower() not in (job.title or "").lower():
            continue
        if location and location.lower() not in (job.location or "").lower():
            continue
        filtered.append(job)
    return {"jobs": filtered}


@router.post("/analyze")
def analyze_job_endpoint(
    job_id: str,
    workspace_id: str = "default",
    db: Session = Depends(get_session),  # noqa: B008
):
    repo = JobRepository(db)
    job = repo.get(job_id=job_id, workspace_id=workspace_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    result = analyze_job(text=job.description or job.title, llm=MockLLMProvider())
    return {"analysis": result}