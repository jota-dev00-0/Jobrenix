from datetime import UTC, datetime

from infra.sources.base import JobSourceResult
from services.job_origin import extract_job_origin


def origin(source, date=None, **metadata):
    result = JobSourceResult(
        source=source,
        title="Dev",
        source_url="https://jobs.example/1",
        posted_at=date,
        raw_metadata=metadata,
    )
    return extract_job_origin(result, collected_at=datetime(2026, 1, 5, tzinfo=UTC))


def test_serpapi_origin_relative_date():
    job = origin("serpapi", "há 3 dias", via="via LinkedIn")
    assert job.publisher == "LinkedIn"
    assert job.published_at == datetime(2026, 1, 2, tzinfo=UTC)
    assert job.date_precision == "approximate"


def test_serpapi_prefers_company_site_link():
    job = origin(
        "serpapi",
        apply_options=[
            {"title": "Board", "link": "https://board.example"},
            {"title": "Company site", "link": "https://company.example"},
        ],
    )
    assert job.apply_url == "https://company.example"


def test_jooble_origin_updated():
    job = origin("jooble", "2026-01-01", source_site="Board")
    assert (job.publisher, job.date_precision) == ("Board", "updated")


def test_radar_origin_validates_date():
    assert origin("radar_empregos", "bad", captured_at="2026-01-01").published_at is None
    assert origin("radar_empregos", "2026-01-01").date_precision == "exact"


def test_tavily_origin_domain_no_date():
    job = origin("tavily")
    assert job.publisher == "jobs.example" and job.published_at is None
