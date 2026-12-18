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
