from __future__ import annotations

from datetime import UTC, datetime

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from core.config import load_settings
from domain.models import Job
from infra.db.session import get_session
from infra.job_service_client import JobServiceError, build_job_service_client
from infra.repositories.job_repo import JobRepository
from infra.repositories.profile_repo import ProfileRepository
from infra.repositories.tool_execution_repo import ToolExecutionRepository
from infra.sources.radar import RadarEmpregosSource
from services.job_analysis_store import get_or_analyze_job
from services.job_origin import parse_date
from services.job_search import discover_jobs

router = APIRouter(prefix="/jobs", tags=["jobs"])


def origin_phrase(data: dict) -> str:
    company = data.get("company") or "empresa não informada"
    publisher = data.get("publisher")
    platform = f"publicada no {publisher}" if publisher else "plataforma não informada"
    source = data.get("source") or "não informada"
    label = {
        "serpapi": "SerpAPI",
        "jooble": "Jooble",
        "radar_empregos": "Radar Empregos",
        "tavily": "Tavily",
    }.get(source, source)
    date = parse_date(data.get("published_at"))
    precision = data.get("date_precision")
    if not date:
        when = " · data não informada"
    elif precision == "updated":
        when = f" · atualizada em {date:%d/%m/%Y}"
    elif precision == "approximate":
        days = max(0, (datetime.now(UTC) - date).days)
        when = f" há cerca de {days} dia" + ("" if days == 1 else "s")
    else:
        when = f" em {date:%d/%m/%Y}"
    partial = (data.get("raw_metadata") or {}).get("partial_description")
    note = " · descrição parcial" if partial else ""
    return f"{company} · {platform}{when} · encontrada via {label}{note}"


def _card(data: dict) -> dict:
    return {**data, "origin_phrase": origin_phrase(data)}


def _published_at(job: Job) -> str | None:
    value = getattr(job, "published_at", None)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, str) and value:
        return value
    raw = getattr(job, "raw_metadata", None)
    if raw is None and hasattr(job, "model_dump"):
        dumped = job.model_dump(mode="json")
        raw = dumped.get("raw_metadata") if isinstance(dumped, dict) else None
    posted = (raw or {}).get("posted_at")
    try:
        return datetime.fromisoformat(posted).isoformat() if isinstance(posted, str) else None
    except ValueError:
        return None


def _job_url(job: Job) -> str | None:
    value = getattr(job, "source_url", None)
    if value is not None:
        return str(value)
    if hasattr(job, "model_dump"):
        dumped = job.model_dump(mode="json")
        if isinstance(dumped, dict):
            value = dumped.get("source_url")
            if value:
                return str(value)
    return None


def job_reference(db, *, workspace_id: str, job_id: str) -> dict[str, object]:
    job = JobRepository(db).get(job_id=job_id, workspace_id=workspace_id)
    if job is None:
        try:
            remote = build_job_service_client().get(workspace_id=workspace_id, job_id=job_id)
        except JobServiceError:
            remote = None
        if remote:
            return {
                "job_id": job_id,
                "job_url": remote.get("source_url"),
                "published_at": remote.get("published_at"),
            }

    if job is None:
        return {"job_id": job_id, "job_url": None, "published_at": None}
    return {
        "job_id": job.id,
        "job_url": _job_url(job),
        "published_at": _published_at(job),
    }


def include_job_reference(
    db, *, workspace_id: str, payload: dict[str, object]
) -> dict[str, object]:
    candidate = payload.get("job_id")
    if not isinstance(candidate, str) or not candidate:
        draft = payload.get("draft")
        if isinstance(draft, dict):
            candidate = draft.get("job_id")
    if not isinstance(candidate, str) or not candidate:
        return payload
    return {**payload, **job_reference(db, workspace_id=workspace_id, job_id=candidate)}


class DiscoverJobsRequest(BaseModel):
    role: str = Field(min_length=1)
    location: str | None = None
    seniority: str | None = None
    work_model: str | None = None
    technologies: list[str] = Field(default_factory=list)
    limit: int = Field(default=10, ge=1, le=50)
    workspace_id: str = "default"
    sources: list[str] | None = None
    profile_id: str | None = None
    days: int | None = None
    hide_unknown: bool = False


@router.get("/list")
def list_jobs_endpoint(
    workspace_id: str = "default",
    status: str | None = None,
    db: Session = Depends(get_session),  # noqa: B008
):
    if load_settings().job_service_api_key:
        try:
            remote_jobs = build_job_service_client().list_jobs(workspace_id=workspace_id)
        except JobServiceError as exc:
            raise HTTPException(exc.status_code, exc.detail) from exc
        if status:
            remote_jobs = [job for job in remote_jobs if job.get("status") == status]
        return {"jobs": [_card(job) for job in remote_jobs]}
    repo = JobRepository(db)
    stored_jobs = repo.list_jobs(workspace_id=workspace_id, status=status)
    return {"jobs": [_card(job.model_dump(mode="json")) for job in stored_jobs]}


@router.get("/search")
def search_jobs_endpoint(
    title: str | None = None,
    location: str | None = None,
    workspace_id: str = "default",
    db: Session = Depends(get_session),  # noqa: B008
):
    if load_settings().job_service_api_key:
        try:
            remote_jobs = build_job_service_client().list_jobs(workspace_id=workspace_id)
        except JobServiceError as exc:
            raise HTTPException(exc.status_code, exc.detail) from exc
        remote_filtered = []
        for job in remote_jobs:
            if title and title.lower() not in (job.get("title") or "").lower():
                continue
            if location and location.lower() not in (job.get("location") or "").lower():
                continue
            remote_filtered.append(_card(job))
        return {"jobs": remote_filtered}
    repo = JobRepository(db)
    stored_jobs = repo.list_jobs(workspace_id=workspace_id)
    filtered = []
    for stored_job in stored_jobs:
        if title and title.lower() not in (stored_job.title or "").lower():
            continue
        if location and location.lower() not in (stored_job.location or "").lower():
            continue
        filtered.append(stored_job)
    return {"jobs": [_card(item.model_dump(mode="json")) for item in filtered]}


@router.post("/discover")
def discover_jobs_endpoint(
    request: DiscoverJobsRequest,
    db: Session = Depends(get_session),  # noqa: B008
):
    if load_settings().job_service_api_key:
        evidence = []
        if request.profile_id:
            profile = ProfileRepository(db).get_latest(
                workspace_id=request.workspace_id, profile_id=request.profile_id
            )
            if profile and profile.confirmed:
                evidence = profile.skills + [e.role for e in profile.experiences]
        try:
            result = build_job_service_client().discover(
                {
                    **request.model_dump(mode="json"),
                    "evidence": evidence,
                }
            )
        except JobServiceError as exc:
            raise HTTPException(exc.status_code, exc.detail) from exc
        return {**result, "jobs": [_card(item) for item in result["jobs"]]}
    job_repo = JobRepository(db)
    tool_repo = ToolExecutionRepository(db)
    result = discover_jobs(
        role=request.role,
        location=request.location,
        seniority=request.seniority,
        work_model=request.work_model,
        technologies=request.technologies,
        limit=request.limit,
        workspace_id=request.workspace_id,
        sources=request.sources,
        job_repo=job_repo,
        tool_execution_repo=tool_repo,
    )
    jobs = result["jobs"]
    if not isinstance(jobs, list):
        raise TypeError("Expected a list of jobs")
    return {**result, "jobs": [_card(item) for item in jobs]}


@router.post("/analyze")
def analyze_job_endpoint(
    job_id: str,
    workspace_id: str = "default",
    db: Session = Depends(get_session),  # noqa: B008
):
    if load_settings().job_service_api_key:
        try:
            return build_job_service_client().analyze(workspace_id=workspace_id, job_id=job_id)
        except JobServiceError as exc:
            raise HTTPException(exc.status_code, exc.detail) from exc
    repo = JobRepository(db)
    job = repo.get(job_id=job_id, workspace_id=workspace_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    radar_id = job.raw_metadata.get("radar_id")
    if job.source == "radar_empregos" and radar_id is not None:
        try:
            detail = RadarEmpregosSource().detail(radar_id)
        except (httpx.HTTPError, ValueError):
            detail = {}
        description = detail.get("description")
        if isinstance(description, str) and description.strip():
            job.description = description.strip()
    result = get_or_analyze_job(job, repo=repo)
    return {"analysis": result, **job_reference(db, workspace_id=workspace_id, job_id=job_id)}


class ManualJobRequest(BaseModel):
    workspace_id: str = "default"
    title: str
    company: str
    description: str
    source_url: str | None = None


@router.post("/manual", status_code=201)
def create_manual_endpoint(request: ManualJobRequest):
    try:
        return build_job_service_client().create_manual(request.model_dump(mode="json"))
    except JobServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


class MatchJobRequest(BaseModel):
    workspace_id: str = "default"
    job_id: str
    profile_id: str


@router.post("/match")
def match_job_endpoint(request: MatchJobRequest, db: Session = Depends(get_session)):  # noqa: B008
    profile = ProfileRepository(db).get_latest(
        workspace_id=request.workspace_id, profile_id=request.profile_id
    )
    if profile is None:
        raise HTTPException(404, "Profile not found")
    if not profile.confirmed:
        raise HTTPException(422, "Profile must be confirmed")
    claims = profile.skills + profile.soft_skills
    claims.extend(e.role for e in profile.experiences)
    claims.extend(a for e in profile.experiences for a in e.achievements)
    claims.extend(p.description or "" for p in profile.projects)
    claims.extend(t for p in profile.projects for t in p.technologies)
    try:
        return build_job_service_client().match(
            {
                "workspace_id": request.workspace_id,
                "job_id": request.job_id,
                "evidence": [claim for claim in claims if claim],
            }
        )
    except JobServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


@router.get("/history")
def history_jobs_endpoint(workspace_id: str = "default"):
    try:
        jobs = build_job_service_client().list_jobs(workspace_id=workspace_id, history=True)
        return {"jobs": [_card(job) for job in jobs]}
    except JobServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


class ResolveUrlRequest(BaseModel):
    workspace_id: str = "default"
    url: str


@router.post("/resolve-url")
def resolve_url_endpoint(request: ResolveUrlRequest):
    try:
        return build_job_service_client().resolve_url(request.model_dump(mode="json"))
    except JobServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


@router.get("/search-session/{search_id}")
def reorder_search_endpoint(search_id: str, workspace_id: str = "default", mode: str = "relevance"):
    try:
        result = build_job_service_client().reorder(
            workspace_id=workspace_id, search_id=search_id, mode=mode
        )
        return {**result, "jobs": [_card(item) for item in result["jobs"]]}
    except JobServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
