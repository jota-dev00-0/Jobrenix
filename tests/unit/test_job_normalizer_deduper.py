from datetime import UTC, datetime

from infra.sources.base import JobSourceResult
from services.job_deduper import dedupe_jobs
from services.job_normalizer import normalize_job


def test_normalize_job_preserves_source_and_url() -> None:
    result = JobSourceResult(
        source="tavily", source_url="https://example.com/1", title="Dev", company="Acme"
    )
    job = normalize_job(
        result,
        workspace_id="ws1",
        job_id="j1",
        collected_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    assert job.source == "tavily"
    assert str(job.source_url) == "https://example.com/1"
    assert job.raw_metadata["sources"] == ["tavily"]


def test_dedupe_merges_sources_and_keeps_provenance() -> None:
    a = normalize_job(
        JobSourceResult(
            source="tavily", source_url="https://example.com/1", title="Dev", company="Acme"
        ),
        workspace_id="ws1",
        job_id="j1",
    )
    b = normalize_job(
        JobSourceResult(
            source="radar_empregos",
            source_url="https://example.com/1",
            title="Dev",
            company="Acme",
        ),
        workspace_id="ws1",
        job_id="j2",
    )
    out = dedupe_jobs([a, b])
    assert len(out) == 1
    assert out[0].raw_metadata["sources"] == ["tavily", "radar_empregos"]


def test_dedupe_distinct_jobs() -> None:
    a = normalize_job(
        JobSourceResult(
            source="tavily", source_url="https://example.com/1", title="Dev", company="Acme"
        ),
        workspace_id="ws1",
        job_id="j1",
    )
    b = normalize_job(
        JobSourceResult(
            source="tavily",
            source_url="https://example.com/2",
            title="Designer",
            company="Acme",
        ),
        workspace_id="ws1",
        job_id="j2",
    )
    out = dedupe_jobs([a, b])
    assert len(out) == 2


def test_dedupe_by_content_keeps_richer_serpapi_description() -> None:
    jooble = normalize_job(
        JobSourceResult(
            source="jooble",
            source_url="https://jooble.org/j/1",
            title="Python Developer",
            company="Acme",
            location="Remote",
            description="Short snippet about python role.",
        ),
        workspace_id="ws1",
        job_id="j1",
    )
    serpapi = normalize_job(
        JobSourceResult(
            source="serpapi",
            source_url="https://www.linkedin.com/jobs/view/999",
            title="Python Developer",
            company="Acme",
            location="Remote",
            description=(
                "Short snippet about python role. "
                "Full description with responsibilities, qualifications, and benefits. "
                "Build APIs, work with FastAPI, collaborate with product."
            ),
        ),
        workspace_id="ws1",
        job_id="j2",
    )
    out = dedupe_jobs([jooble, serpapi])
    assert len(out) == 1
    assert out[0].source == "serpapi"
    assert "Full description with responsibilities" in (out[0].description or "")
    assert set(out[0].raw_metadata["sources"]) == {"jooble", "serpapi"}


def test_normalize_populates_requirements(job_client, monkeypatch) -> None:
    from unittest.mock import Mock

    from infra.repositories.job_repo import JobRepository

    result = JobSourceResult(
        source="test",
        source_url="https://example.org/job",
        title="Dev",
        description="Requisitos:\n- SQL\n- Python\nDiferenciais: Go",
    )
    job = normalize_job(result, workspace_id="ws", job_id="j")
    db = Mock()
    db.scalar.return_value = None
    saved = JobRepository(db).upsert(job)
    assert saved.model_dump(mode="json")["requirements"] == ["SQL", "Python"]
    assert db.add.call_args.args[0].requirements_json == saved.requirements

    from infra.llm.provider import MockLLMProvider
    from services import job_analysis_store, job_search
    from tests.integration.test_full_flow import FakeSource

    client, ws = job_client
    result.description = "Usar SQL diariamente"
    monkeypatch.setattr(job_search, "_build_sources", lambda *a, **kw: [FakeSource(result)])
    provider = MockLLMProvider(
        {
            "role": "Dev",
            "required_skills": ["SQL"],
            "evidence": {"required_skills": ["Usar SQL diariamente"]},
        }
    )
    monkeypatch.setattr(job_analysis_store, "build_llm", lambda **kw: provider)
    before = client.post("/api/jobs/discover", json={"workspace_id": ws, "role": "Dev"}).json()[
        "jobs"
    ][0]
    assert before["requirements"] == []
    assert client.post(
        "/api/jobs/analyze", params={"workspace_id": ws, "job_id": before["id"]}
    ).is_success
    after = client.get("/api/jobs/list", params={"workspace_id": ws}).json()["jobs"][0]
    assert after["id"] == before["id"] and after["requirements"] == ["SQL"]


def test_normalize_origin_without_company():
    result = JobSourceResult(source="tavily", source_url="https://jobs.example/1", title="Dev")
    job = normalize_job(result, workspace_id="ws", job_id="1")
    assert job.company is None and job.publisher == "jobs.example"
    assert job.apply_url == str(result.source_url)
