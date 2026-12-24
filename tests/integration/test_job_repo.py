import os
from datetime import UTC, datetime

import pytest

from domain.enums import JobVerificationStatus
from domain.models import Job
from infra.db.migrations.init_db import init_db
from infra.db.session import get_sessionmaker
from infra.repositories.job_repo import JobRepository


def _job(
    job_id: str,
    dedupe_key: str,
    source: str = "tavily",
    workspace_id: str = "ws-jobs",
) -> Job:
    return Job(
        id=job_id,
        workspace_id=workspace_id,
        source=source,
        source_url="https://example.com/job",
        collected_at=datetime(2026, 1, 1, tzinfo=UTC),
        title="Python Dev",
        company="Acme",
        status=JobVerificationStatus.UNVERIFIED,
        dedupe_key=dedupe_key,
        raw_metadata={"sources": [source]},
    )


@pytest.mark.integration
def test_job_repo_upsert_is_idempotent() -> None:
    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL not set")
    init_db(url)
    Session = get_sessionmaker(url)
    with Session() as session:
        repo = JobRepository(session)
        ws = "ws-jobs-idem"
        repo.upsert(_job("j1", "dk1", "tavily", workspace_id=ws))
        repo.upsert(_job("j2", "dk1", "radar_empregos", workspace_id=ws))
        jobs = repo.list_jobs(workspace_id=ws)
        assert len(jobs) == 1
        assert sorted(jobs[0].raw_metadata["sources"]) == ["radar_empregos", "tavily"]


@pytest.mark.integration
def test_job_repo_filters_by_status() -> None:
    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL not set")
    init_db(url)
    Session = get_sessionmaker(url)
    with Session() as session:
        repo = JobRepository(session)
        ws = "ws-jobs-filter"
        repo.upsert(
            _job("j10", "dk10", workspace_id=ws).model_copy(
                update={"status": JobVerificationStatus.ACTIVE}
            )
        )
        repo.upsert(
            _job("j11", "dk11", workspace_id=ws).model_copy(
                update={"status": JobVerificationStatus.EXPIRED}
            )
        )
        active = repo.list_jobs(workspace_id=ws, status="active")
        assert len(active) == 1
        assert all(j.status == JobVerificationStatus.ACTIVE for j in active)


@pytest.mark.integration
def test_route_analysis_survives_new_session(monkeypatch) -> None:
    from uuid import uuid4

    from api.routes_jobs import analyze_job_endpoint
    from infra.llm.provider import MockLLMProvider
    from services import job_analysis_store

    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL not set")
    init_db(url)
    factory = get_sessionmaker(url)
    job = _job(str(uuid4()), str(uuid4()))
    job.description = "Responsabilidades: Criar APIs\nRequisitos: SQL"
    provider = MockLLMProvider({"role": []})
    monkeypatch.setattr(job_analysis_store, "build_llm", lambda **kw: provider)
    with factory() as db:
        JobRepository(db).upsert(job)
    for _ in range(2):
        with factory() as db:
            response = analyze_job_endpoint(job.id, job.workspace_id, db)
            assert response["analysis"].evidence["responsibilities"] == ["Criar APIs"]
            stored = JobRepository(db).get(job_id=job.id, workspace_id=job.workspace_id)
            assert stored and stored.requirements == ["SQL"]
    assert len(provider.prompts) == 1


@pytest.fixture
def origin_repo():
    with get_sessionmaker(os.environ["DATABASE_URL"])() as session:
        yield JobRepository(session)


def test_upsert_preserves_published_at(origin_repo):
    first = _job("a", "same")
    first.published_at = first.collected_at
    first.date_precision = "exact"
    first.analysis_json = {"analysis": {"role": "Dev"}}
    origin_repo.upsert(first)
    saved = origin_repo.upsert(_job("b", "same"))
    assert saved.published_at == first.published_at and saved.date_precision == "exact"
    assert saved.analysis_json == first.analysis_json


def test_upsert_accumulates_platforms_and_links(origin_repo):
    first = _job("a", "same")
    first.publisher = "Board"
    second = _job("b", "same", "jooble")
    second.publisher = "Portal"
    second.apply_url = "https://company.example/apply"
    origin_repo.upsert(first)
    saved = origin_repo.upsert(second)
    assert saved.raw_metadata["publishers"] == ["Board", "Portal"]
    assert saved.raw_metadata["links"] == [str(first.source_url), second.apply_url]


def test_upsert_invalid_date_preserves_valid(origin_repo):
    job = _job("a", "same")
    from api.routes_jobs import origin_phrase

    fresh = _job("invalid", "other")
    fresh.raw_metadata["posted_at"] = "invalid"
    saved = origin_repo.upsert(fresh)
    assert saved.published_at is saved.date_precision is None
    assert "data não informada" in origin_phrase(saved.model_dump(mode="json"))
    job.raw_metadata["posted_at"] = job.collected_at.isoformat()
    origin_repo.upsert(job)
    job.raw_metadata["posted_at"] = "invalid"
    assert origin_repo.upsert(job).published_at == job.collected_at
