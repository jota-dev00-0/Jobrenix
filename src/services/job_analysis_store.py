from hashlib import sha256

from pydantic import ValidationError

from domain.models import Job
from infra.llm.provider import LLMProvider, build_llm
from infra.repositories.job_repo import JobRepository
from services.job_analyzer import JobAnalysis, analyze_job


def get_or_analyze_job(
    job: Job, *, repo: JobRepository | None = None, llm: LLMProvider | None = None
) -> JobAnalysis:
    text = job.description or ""
    digest = sha256(text.encode()).hexdigest()
    cached = job.analysis_json or {}
    if cached.get("description_hash") == digest:
        return JobAnalysis.model_validate(cached["analysis"])
    try:
        result = analyze_job(text=text, llm=llm or build_llm(mock_payload={"role": job.title}))
    except ValidationError:
        result = analyze_job(text=text)
    result.role = job.title
    result.company = job.company or result.company
    result.location = job.location or result.location
    job.requirements = result.required_skills.copy()
    job.analysis_json = {"description_hash": digest, "analysis": result.model_dump()}
    if repo:
        repo.upsert(job)
    return result
