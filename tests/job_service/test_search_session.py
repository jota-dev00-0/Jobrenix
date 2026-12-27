from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from job_service.app import create_app
from job_service.models import Job
from job_service.search import SearchPage, SearchSource


def test_search_session_order(repository, monkeypatch):
    from job_service import search_api

    now = datetime.now(UTC)
    calls = []

    def fetch(page, days):
        calls.append((page, days))
        jobs = [
            Job(
                id="recent",
                workspace_id="one",
                source="fake",
                title="Dev",
                dedupe_key="recent",
                collected_at=now - timedelta(days=1),
                published_at=now - timedelta(days=1),
                description="Requisitos: Java",
            ),
            Job(
                id="old",
                workspace_id="one",
                source="fake",
                title="Dev",
                dedupe_key="old",
                collected_at=now,
                published_at=now - timedelta(days=9),
                description="Requisitos: Python",
            ),
        ]
        return SearchPage(jobs)

    monkeypatch.setattr(search_api, "build_sources", lambda **kwargs: [SearchSource("fake", fetch)])
    client = TestClient(
        create_app(api_key="test-key", repository=repository),
        headers={"Authorization": "Bearer test-key"},
    )
    result = client.post(
        "/v1/jobs/discover",
        json={
            "workspace_id": "one",
            "role": "Dev",
            "days": 7,
            "limit": 10,
            "evidence": ["Java"],
        },
    )
    assert result.status_code == 200, result.text
    payload = result.json()
    assert [job["id"] for job in payload["jobs"]] == ["recent"]
    assert payload["discarded_by_date"] == 1
    search_id = payload["search_id"]
    reordered = client.get(
        f"/v1/jobs/search-session/{search_id}",
        params={
            "workspace_id": "one",
            "mode": "collected",
        },
    )
    assert reordered.status_code == 200
    assert [job["id"] for job in reordered.json()["jobs"]] == ["recent"]
    assert calls == [(1, None)]
    assert (
        client.get(
            f"/v1/jobs/search-session/{search_id}",
            params={
                "workspace_id": "other",
            },
        ).status_code
        == 404
    )


def test_tavily_source_passes_period_and_normalizes_date(monkeypatch):
    import json

    import httpx
    from job_service.sources import build_sources

    monkeypatch.setenv("TAVILY_API_KEY", "test-key")
    seen = {}

    def respond(request):
        seen.update(json.loads(request.content))
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "title": "Dev",
                        "url": "https://example.org/job",
                        "content": "Requisitos: Python",
                        "published_date": "2026-12-25T00:00:00Z",
                    }
                ]
            },
        )

    sources = build_sources(
        role="Dev",
        workspace_id="one",
        location=None,
        limit=5,
        selected=["tavily"],
        transport=httpx.MockTransport(respond),
    )
    page = sources[0].fetch(1, 7)
    assert seen["time_range"] == "week"
    assert page.jobs[0].requirements == ["Python"]
    assert page.jobs[0].published_at.isoformat() == "2026-12-25T00:00:00+00:00"
