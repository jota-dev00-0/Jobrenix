import httpx

from core.config import Settings
from infra.sources.base import JobSearchQuery
from infra.sources.jooble import JoobleSource
from infra.sources.radar import RadarEmpregosSource
from infra.sources.serpapi import SerpApiJobsSource
from infra.sources.tavily import TavilySource


def test_tavily_not_configured() -> None:
    source = TavilySource(api_key="")
    assert source.configured() is False


def test_tavily_search_maps_results() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == httpx.URL("https://api.tavily.com/search")
        body = request.read().decode()
        assert "python" in body.lower()
        assert "secret" in body
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "title": "Python Dev",
                        "url": "https://example.com/1",
                        "content": "desc",
                        "score": 0.9,
                    }
                ]
            },
        )

    source = TavilySource(api_key="secret", transport=httpx.MockTransport(handler))
    out = source.search(JobSearchQuery(role="Python", location="Remote", limit=5))
    assert out[0].source == "tavily"
    assert out[0].raw_metadata["publisher"] == "example.com"
    assert out[0].posted_at is None
    assert str(out[0].source_url) == "https://example.com/1"


def test_jooble_search_maps_results() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == httpx.URL("https://br.jooble.org/api/jkey")
        body = request.read().decode()
        assert "Python" in body
        assert "Remote" in body
        return httpx.Response(
            200,
            json={
                "totalCount": 1,
                "jobs": [
                    {
                        "id": 99,
                        "title": "Python Dev",
                        "location": "Remote",
                        "snippet": "Build APIs with Python and FastAPI.",
                        "salary": "10000",
                        "source": "example.com",
                        "type": "Full-time",
                        "link": "https://jobs.example/2",
                        "company": "Acme",
                        "updated": "2026-12-01T10:00:00Z",
                    }
                ],
            },
        )

    source = JoobleSource(api_key="jkey", transport=httpx.MockTransport(handler))
    out = source.search(JobSearchQuery(role="Python", location="Remote", limit=5))
    assert out[0].source == "jooble"
    assert out[0].company == "Acme"
    assert out[0].description == "Build APIs with Python and FastAPI."
    assert str(out[0].source_url) == "https://jobs.example/2"
    assert out[0].posted_at == "2026-12-01T10:00:00Z"


def test_jooble_uses_configured_regional_domain() -> None:
    hosts: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        return httpx.Response(200, json={"jobs": []})

    source = JoobleSource(
        api_key="jkey",
        settings=Settings(jooble_domain="https://uk.jooble.org/"),
        transport=httpx.MockTransport(handler),
    )
    source.search(JobSearchQuery(role="Python", limit=5))
    assert hosts == ["uk.jooble.org"]


def test_serpapi_search_maps_descriptive_results() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.copy_with(query=None) == httpx.URL("https://serpapi.com/search.json")
        assert request.url.params["engine"] == "google_jobs"
        assert request.url.params["q"] == "Python senior remoto"
        assert request.url.params["api_key"] == "skey"
        assert request.url.params["location"] == "Brazil"
        return httpx.Response(
            200,
            json={
                "jobs_results": [
                    {
                        "title": "Senior Python Engineer",
                        "company_name": "Acme",
                        "location": "São Paulo, SP",
                        "via": "via LinkedIn",
                        "description": "Work on backend systems.",
                        "job_highlights": [
                            {"title": "Qualifications", "items": ["Python", "FastAPI"]},
                            {"title": "Responsibilities", "items": ["Build APIs"]},
                        ],
                        "detected_extensions": {
                            "posted_at": "2 days ago",
                            "schedule_type": "Full-time",
                            "work_from_home": True,
                        },
                        "apply_options": [
                            {"title": "LinkedIn", "link": "https://linkedin.com/jobs/view/1"}
                        ],
                        "job_id": "abc123",
                    }
                ]
            },
        )

    source = SerpApiJobsSource(
        api_key="skey",
        transport=httpx.MockTransport(handler),
        settings=Settings(serpapi_gl="br", serpapi_hl="pt"),
    )
    out = source.search(
        JobSearchQuery(role="Python", seniority="senior", work_model="remoto", location="Brazil")
    )
    assert out[0].source == "serpapi"
    assert out[0].company == "Acme"
    assert str(out[0].source_url) == "https://linkedin.com/jobs/view/1"
    assert "Work on backend systems." in (out[0].description or "")
    assert "Qualifications:\nPython\nFastAPI" in (out[0].description or "")
    assert "Build APIs" in (out[0].description or "")
    assert out[0].posted_at == "2 days ago"


def test_radar_is_public_and_configured_without_key() -> None:
    source = RadarEmpregosSource()
    assert source.configured() is True


def test_radar_search_maps_results() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/portal/jobs"
        assert "X-API-Key" not in request.headers
        assert request.url.params["q"] == "Dev"
        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "id": 321,
                        "title": "Dev",
                        "company": "X",
                        "url": "https://radar.example/3",
                        "skills": ["Python"],
                        "published_at": "2026-12-18T12:00:00-03:00",
                    }
                ]
            },
        )

    source = RadarEmpregosSource(
        transport=httpx.MockTransport(handler),
        settings=Settings(radar_fetch_details=False),
    )
    out = source.search(JobSearchQuery(role="Dev"))
    assert out[0].title == "Dev"
    assert out[0].company == "X"
    assert out[0].source == "radar_empregos"
    assert out[0].description == "Skills: Python"


def test_radar_search_uses_portal_detail() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/321"):
            return httpx.Response(
                200,
                json={"description": "Detalhe real da vaga", "skills": ["Python"]},
            )
        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "id": 321,
                        "title": "Dev",
                        "url": "https://radar.example/3",
                    }
                ]
            },
        )

    source = RadarEmpregosSource(
        transport=httpx.MockTransport(handler),
        settings=Settings(radar_request_delay_seconds=0),
    )
    out = source.search(JobSearchQuery(role="Dev", limit=1))
    assert out[0].description == "Detalhe real da vaga"


def test_adapter_handles_invalid_payload_shape() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"unexpected": []})

    source = TavilySource(api_key="secret", transport=httpx.MockTransport(handler))
    out = source.search(JobSearchQuery(role="Python"))
    assert out == []


def test_serpapi_job_highlights_structured() -> None:
    from services.job_normalizer import normalize_job

    blocks = {
        "Responsibilities": ["Criar APIs\nTestar"],
        "Qualifications": ["SQL", "Python"],
        "Benefits": ["VR"],
    }
    item = {
        "title": "Dev",
        "link": "https://example.org/job",
        "description": "A\nB",
        "job_highlights": [{"title": k, "items": v} for k, v in blocks.items()],
    }
    source = SerpApiJobsSource(
        api_key="test",
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"jobs_results": [item]})),
    )
    result = source.search(JobSearchQuery(role="Dev"))[0]
    assert result.raw_metadata["job_highlights"] == {k.lower(): v for k, v in blocks.items()}
    expected = "A\nB\nResponsibilities:\nCriar APIs\nTestar"
    expected += "\nQualifications:\nSQL\nPython\nBenefits:\nVR"
    assert result.description == expected
    job = normalize_job(result, workspace_id="ws", job_id="j")
    assert job.requirements == ["SQL", "Python"]


def test_jooble_partial_description() -> None:
    listing = {"link": "https://example.org/job", "title": "Dev", "snippet": "Trecho"}
    source = JoobleSource(
        api_key="test",
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"jobs": [listing]})),
    )
    result = source.search(JobSearchQuery(role="Dev"))[0]
    from api.routes_jobs import origin_phrase
    from services.job_normalizer import normalize_job

    job = normalize_job(result, workspace_id="w", job_id="j")
    assert "descrição parcial" in origin_phrase(job.model_dump(mode="json"))
    assert job.apply_url == listing["link"]
    assert result.raw_metadata["partial_description"] is True
    assert result.raw_metadata["apply_url"] == listing["link"] == str(result.source_url)


def test_serpapi_application_options():
    from services.job_normalizer import normalize_job

    options = [
        {"title": "Board", "link": "https://board.example/job"},
        {"title": "Company site", "link": "https://company.example/job"},
    ]
    item = {"title": "Dev", "via": " via Board ", "apply_options": options}
    source = SerpApiJobsSource(
        api_key="test",
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"jobs_results": [item]})),
    )
    result = source.search(JobSearchQuery(role="Dev"))[0]
    assert result.raw_metadata["via"] == "via Board"
    assert result.raw_metadata["apply_options"] == options
    job = normalize_job(result, workspace_id="ws", job_id="j")
    assert job.publisher == "Board" and job.apply_url == options[1]["link"]


def test_radar_detail_on_demand(job_client, monkeypatch):
    from api import routes_jobs
    from services import job_search

    calls = []

    def handler(request):
        calls.append(request.url.path)
        if request.url.path.endswith("/11"):
            return httpx.Response(200, json={"description": "Requisitos: F#"})
        return httpx.Response(
            200,
            json={
                "items": [
                    {"id": i, "title": f"Dev {i}", "url": f"https://jobs.example/{i}"}
                    for i in range(12)
                ]
            },
        )

    source = RadarEmpregosSource(
        transport=httpx.MockTransport(handler), settings=Settings(radar_fetch_details=False)
    )
    client, ws = job_client
    monkeypatch.setattr(job_search, "_build_sources", lambda *a, **kw: [source])
    monkeypatch.setattr(routes_jobs, "RadarEmpregosSource", lambda: source)
    items = client.post(
        "/api/jobs/discover", json={"role": "Dev", "limit": 12, "workspace_id": ws}
    ).json()["jobs"]
    assert len(calls) == 1 and items[11]["raw_metadata"]["radar_id"] == 11
    response = client.post(
        "/api/jobs/analyze", params={"workspace_id": ws, "job_id": items[11]["id"]}
    )
    assert response.json()["analysis"]["required_skills"] == ["F#"]
    assert calls[-1].endswith("/11")
    assert len(calls) == 2


def test_radar_not_active_without_evidence(job_client, monkeypatch):
    from datetime import UTC, datetime

    from services import job_search
    from tests.integration.test_full_flow import FakeSource

    client, ws = job_client
    recent = RadarEmpregosSource._map_result(
        {
            "title": "Dev",
            "url": "https://jobs.example/1",
            "published_at": datetime.now(UTC).isoformat(),
        },
        detail={},
        query=JobSearchQuery(role="Dev"),
    )
    monkeypatch.setattr(job_search, "_build_sources", lambda *a, **kw: [FakeSource(recent)])
    job = client.post("/api/jobs/discover", json={"role": "Dev", "workspace_id": ws}).json()[
        "jobs"
    ][0]
    assert job["published_at"] and job["status"] == "unverified"
    result = RadarEmpregosSource._map_result(
        {"title": "Dev", "url": "https://jobs.example/1", "published_at": "bad"},
        detail={},
        query=JobSearchQuery(role="Dev"),
    )
    assert result.raw_metadata.get("status") != "active"
    assert result.posted_at is None
