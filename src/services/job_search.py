from __future__ import annotations

from typing import Literal, cast
from uuid import uuid4

from core.config import Settings, load_settings
from domain.enums import JobVerificationStatus
from domain.models import Job, ToolExecution
from infra.repositories.job_repo import JobRepository
from infra.repositories.tool_execution_repo import ToolExecutionRepository
from infra.sources.base import (
    JobSearchQuery,
    JobSource,
    JobSourceResult,
    run_source_search,
    sanitize_parameters,
)
from infra.sources.jooble import JoobleSource
from infra.sources.radar import RadarEmpregosSource
from infra.sources.serpapi import SerpApiJobsSource
from infra.sources.tavily import TavilySource
from services.job_deduper import dedupe_jobs
from services.job_normalizer import normalize_job
from services.job_verification import classify_job_status


def _build_sources(settings: Settings, selected: list[str] | None = None) -> list[JobSource]:
    # serpapi first: richer descriptions; jooble after: fast discovery/snippets.
    all_sources: list[JobSource] = [
        SerpApiJobsSource(api_key=settings.serpapi_api_key, settings=settings),
        JoobleSource(api_key=settings.jooble_api_key, settings=settings),
        RadarEmpregosSource(settings=settings),
        TavilySource(api_key=settings.tavily_api_key),
    ]
    if not selected:
        return all_sources
    selected_set = {name.strip().lower() for name in selected if name.strip()}
    return [source for source in all_sources if source.name.lower() in selected_set]


def _normalized_status(
    result: JobSourceResult, *, fallback_status: JobVerificationStatus
) -> JobVerificationStatus:
    if result.posted_at or result.raw_metadata.get("status"):
        explicit = result.raw_metadata.get("status")
        explicit_status = explicit if isinstance(explicit, str) else None
        status = classify_job_status(posted_at=result.posted_at, explicit_status=explicit_status)
        if (
            result.source == "radar_empregos"
            and status == JobVerificationStatus.ACTIVE
            and (explicit_status or "").strip().lower() not in {"active", "open"}
        ):
            return JobVerificationStatus.UNVERIFIED
        return status
    return fallback_status


def discover_jobs(
    *,
    role: str,
    location: str | None = None,
    seniority: str | None = None,
    work_model: str | None = None,
    technologies: list[str] | None = None,
    limit: int = 10,
    workspace_id: str = "default",
    sources: list[str] | None = None,
    job_repo: JobRepository,
    tool_execution_repo: ToolExecutionRepository | None = None,
    settings: Settings | None = None,
) -> dict[str, object]:
    cfg = settings or load_settings()
    query = JobSearchQuery(
        role=role,
        location=location,
        seniority=seniority,
        work_model=work_model,
        technologies=technologies or [],
        limit=limit,
    )
    selected_sources = _build_sources(cfg, selected=sources)
    source_statuses: list[dict[str, object]] = []
    normalized_jobs: list[Job] = []

    for source in selected_sources:
        outcome = run_source_search(source, query)
        source_statuses.append(
            {
                "source": outcome.source,
                "status": outcome.status,
                "configured": source.configured(),
                "results_count": len(outcome.results),
                "error": outcome.error,
            }
        )
        if tool_execution_repo is not None:
            status = cast(Literal["success", "error", "skipped"], outcome.status)
            tool_execution_repo.log(
                ToolExecution(
                    id=uuid4().hex,
                    workspace_id=workspace_id,
                    tool=f"job_source:{outcome.source}",
                    status=status,
                    parameters=sanitize_parameters(
                        {
                            "role": query.role,
                            "location": query.location,
                            "seniority": query.seniority,
                            "work_model": query.work_model,
                            "technologies": query.technologies,
                            "limit": query.limit,
                            "workspace_id": workspace_id,
                        }
                    ),
                    result_summary=f"results={len(outcome.results)}",
                    error=outcome.error,
                )
            )
        for result in outcome.results:
            job = normalize_job(
                result,
                workspace_id=workspace_id,
                job_id=uuid4().hex,
            )
            verified_status = _normalized_status(result, fallback_status=job.status)
            job = job.model_copy(update={"status": verified_status})
            normalized_jobs.append(job)

    deduped = dedupe_jobs(normalized_jobs)
    persisted: list[Job] = [job_repo.upsert(job) for job in deduped]

    return {
        "jobs": [job.model_dump(mode="json") for job in persisted],
        "sources": source_statuses,
        "total_found": len(normalized_jobs),
        "total_persisted": len(persisted),
        "filters": query.model_dump(mode="json"),
    }
