from __future__ import annotations

from fastapi.testclient import TestClient

from api.main import app
from infra.db.session import get_session


class FakeJob:
    def __init__(self, job_id: str, title: str, location: str | None = None):
        self._data = {
            "id": job_id,
            "workspace_id": "default",
            "source": "tavily",
            "source_url": "https://example.com/1",
            "collected_at": "2026-12-18T00:00:00+00:00",
            "title": title,
            "company": "Acme",
            "location": location,
            "description": "desc",
            "requirements": [],
            "status": "active",
            "dedupe_key": "k1",
            "raw_metadata": {
                "sources": ["tavily"],
                "posted_at": "2026-12-01T00:00:00+00:00",
            },
        }
        self.title = title
        self.company = "Acme"
        self.location = location
        self.id = job_id
        self.description = "desc"
        self.requirements = []

    def model_dump(self, mode="json"):
        return dict(self._data)


class FakeJobRepo:
    def __init__(self, session):
        self.session = session

    def list_jobs(self, *, workspace_id: str, status: str | None = None):
        return [FakeJob("j1", "Python Dev", "Remote"), FakeJob("j2", "Go Dev", "SP")]

    def get(self, *, job_id: str, workspace_id: str):
        if job_id == "j1":
            return FakeJob("j1", "Python Dev", "Remote")
        return None


def test_jobs_list_and_search(monkeypatch) -> None:
    from api import routes_jobs

    monkeypatch.setattr(routes_jobs, "JobRepository", FakeJobRepo)
    app.dependency_overrides[get_session] = lambda: object()
    client = TestClient(app, base_url="http://localhost")

    listed = client.get("/api/jobs/list")
    assert listed.status_code == 200
    assert len(listed.json()["jobs"]) == 2

    searched = client.get("/api/jobs/search", params={"title": "python"})
    assert searched.status_code == 200
    assert len(searched.json()["jobs"]) == 1
    app.dependency_overrides.clear()


def test_jobs_discover_endpoint(monkeypatch) -> None:
    from api import routes_jobs

    captured = {}

    class FakeToolRepo:
        def __init__(self, session):
            self.session = session

    def fake_discover_jobs(**kwargs):
        captured.update(kwargs)
        return {
            "jobs": [{"id": "j1", "title": "Python Dev"}],
            "sources": [
                {
                    "source": "tavily",
                    "status": "success",
                    "configured": True,
                    "results_count": 1,
                    "error": None,
                }
            ],
            "total_found": 1,
            "total_persisted": 1,
            "filters": {"role": "Python"},
        }

    monkeypatch.setattr(routes_jobs, "JobRepository", FakeJobRepo)
    monkeypatch.setattr(routes_jobs, "ToolExecutionRepository", FakeToolRepo)
    monkeypatch.setattr(routes_jobs, "discover_jobs", fake_discover_jobs)
    app.dependency_overrides[get_session] = lambda: object()
    client = TestClient(app, base_url="http://localhost")

    resp = client.post(
        "/api/jobs/discover",
        json={"role": "Python", "location": "Remote", "technologies": ["python"], "limit": 5},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_found"] == 1
    assert body["sources"][0]["status"] == "success"
    assert captured["role"] == "Python"
    assert captured["workspace_id"] == "default"
    app.dependency_overrides.clear()


def test_jobs_analyze_includes_job_id_and_published_at(monkeypatch) -> None:
    from api import routes_jobs

    monkeypatch.setattr(routes_jobs, "JobRepository", FakeJobRepo)
    from domain.models import Job
    from infra.llm.provider import MockLLMProvider
    from services import job_analysis_store

    job = Job.model_validate(FakeJob("j1", "Dev").model_dump())
    provider = MockLLMProvider({"role": []})
    monkeypatch.setattr(job_analysis_store, "build_llm", lambda **kw: provider)
    monkeypatch.setattr(FakeJobRepo, "get", lambda self, **kw: job)
    monkeypatch.setattr(FakeJobRepo, "upsert", lambda self, value: value, raising=False)
    app.dependency_overrides[get_session] = lambda: object()
    client = TestClient(app, base_url="http://localhost")

    response = client.post("/api/jobs/analyze?job_id=j1")
    assert response.status_code == 200
    body = response.json()
    assert body["job_id"] == "j1"
    assert body["analysis"]["available"] is False
    assert body["analysis"]["responsibilities"] == []
    assert body["analysis"]["evidence"] == {}
    assert body["analysis"]["message"] == "análise indisponível"
    assert len(provider.prompts) == 1
    assert body["job_url"] == "https://example.com/1"
    assert body["published_at"] == "2026-12-01T00:00:00+00:00"
    app.dependency_overrides.clear()


def test_origin_phrase_precision():
    from api.routes_jobs import origin_phrase

    data = {
        "source": "jooble",
        "publisher": "Board",
        "published_at": "2026-01-02",
        "date_precision": "updated",
    }
    assert (
        origin_phrase(data)
        == "empresa não informada · publicada no Board · "
        "atualizada em 02/01/2026 · encontrada via Jooble"
    )
    assert "data não informada" in origin_phrase({"source": "radar_empregos"})
    partial = {"source": "jooble", "raw_metadata": {"partial_description": True}}
    assert "descrição parcial" in origin_phrase(partial)
    assert "descrição parcial" not in origin_phrase({"source": "serpapi"})
