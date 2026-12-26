from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints

from .models import Job
from .repository import JobRepository

NonBlank = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
router = APIRouter(prefix="/v1/jobs")


class ManualJob(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workspace_id: NonBlank
    title: Annotated[NonBlank, Field(max_length=256)]
    company: Annotated[NonBlank, Field(max_length=256)]
    description: Annotated[NonBlank, Field(max_length=100_000)]
    source_url: HttpUrl | None = None


def repository_for(request: Request) -> JobRepository:
    repository = request.app.state.repository
    if repository is None:
        raise HTTPException(503, "Job database is not configured")
    return repository


Repository = Annotated[JobRepository, Depends(repository_for)]


@router.post("/manual", status_code=201)
def create_manual(payload: ManualJob, repository: Repository):
    identity = uuid4().hex
    job = repository.save(
        Job(
            id=identity,
            workspace_id=payload.workspace_id,
            source="manual",
            source_url=payload.source_url,
            title=payload.title,
            company=payload.company,
            description=payload.description,
            collected_at=datetime.now(UTC),
            dedupe_key=f"manual:{identity}",
            raw_metadata={"input_method": "manual"},
        )
    )
    return {"job_id": job.id, "job": job.model_dump(mode="json")}


@router.get("")
def list_search(repository: Repository, workspace_id: str = Query(min_length=1)):
    return {
        "jobs": [
            job.model_dump(mode="json")
            for job in repository.list_jobs(workspace_id=workspace_id)
            if job.source != "manual"
        ]
    }


@router.get("/history")
def list_history(repository: Repository, workspace_id: str = Query(min_length=1)):
    return {
        "jobs": [
            job.model_dump(mode="json") for job in repository.list_jobs(workspace_id=workspace_id)
        ]
    }


@router.get("/{job_id}")
def get_job(job_id: str, repository: Repository, workspace_id: str = Query(min_length=1)):
    job = repository.get(workspace_id=workspace_id, job_id=job_id)
    if job is None:
        raise HTTPException(404, "Job not found")
    return {"job": job.model_dump(mode="json")}
