import os
from uuid import uuid4

import httpx
from fastapi.testclient import TestClient
from job_service.app import create_app
from job_service.repository import JobRepository

from api.main import app
from domain.models import CandidateProfile
from infra.db.session import get_sessionmaker
from infra.job_service_client import JobServiceClient
from infra.repositories.profile_repo import ProfileRepository


def _setup_manual_job(monkeypatch):
    from api import routes_jobs

    repo = JobRepository(os.environ["JOB_SERVICE_DATABASE_URL"])
    repo.initialize()
    service = TestClient(create_app(api_key="test-key", repository=repo))

    def forward(request):
        response = service.request(
            request.method,
            str(request.url).replace("http://job-service", ""),
            headers=dict(request.headers),
            content=request.content,
        )
        return httpx.Response(response.status_code, json=response.json())

    client = JobServiceClient(
        "http://job-service", "test-key", transport=httpx.MockTransport(forward)
    )
    monkeypatch.setattr(routes_jobs, "build_job_service_client", lambda: client)
    from services import draft_flow

    monkeypatch.setattr(draft_flow, "build_job_service_client", lambda: client)
    workspace = f"manual-{uuid4().hex}"
    with get_sessionmaker(os.environ["DATABASE_URL"])() as db:
        ProfileRepository(db).save_confirmed_profile(
            CandidateProfile(
                id="manual-profile",
                workspace_id=workspace,
                skills=["Java"],
            )
        )
    public = TestClient(app, base_url="http://localhost")
    created = public.post(
        "/api/jobs/manual",
        json={
            "workspace_id": workspace,
            "title": "Dev",
            "company": "Example",
            "description": "Requisitos:\n- Java\nDiferenciais:\n- Docker",
        },
    )
    assert created.status_code == 201, created.text
    identity = created.json()["job_id"]
    assert created.json()["job"]["source_url"] is None
    history = public.get("/api/jobs/history", params={"workspace_id": workspace})
    assert [item["id"] for item in history.json()["jobs"]] == [identity]
    match = public.post(
        "/api/jobs/match",
        json={
            "workspace_id": workspace,
            "job_id": identity,
            "profile_id": "manual-profile",
        },
    )
    assert match.status_code == 200, match.text
    assert [item["requirement"] for item in match.json()["assessment"]["matched"]] == ["Java"]
    assert [item["requirement"] for item in match.json()["assessment"]["gaps"]] == ["Docker"]
    assert (
        public.post(
            "/api/jobs/match",
            json={
                "workspace_id": "other",
                "job_id": identity,
                "profile_id": "manual-profile",
            },
        ).status_code
        == 404
    )
    return public, workspace, identity, repo


def test_manual_job_routes(monkeypatch):
    _, _, _, repo = _setup_manual_job(monkeypatch)
    repo.close()


def test_remote_job_draft(monkeypatch):
    public, workspace, identity, repo = _setup_manual_job(monkeypatch)
    generated = public.post(
        "/api/drafts/generate",
        json={
            "workspace_id": workspace,
            "profile_id": "manual-profile",
            "job_id": identity,
        },
    )
    assert generated.status_code == 200, generated.text
    assert generated.json()["job_id"] == identity
    assert generated.json()["job_url"] is None
    assert generated.json()["draft"]["content"]["target_role"] == "Dev"
    assert generated.json()["validation"]["ok"] is True
    approved = public.post("/api/applications/approve", json={
        "workspace_id": workspace, "draft_id": generated.json()["draft_id"],
    })
    assert approved.status_code == 200, approved.text
    assert approved.json()["job_id"] == identity
    assert {item["format"] for item in approved.json()["exports"]} == {"md", "pdf", "docx"}
    repo.close()


def test_manual_job_ui():
    public = TestClient(app, base_url="http://localhost")
    html = public.get("/").text
    script = public.get("/ui/app.js").text
    for field in ("manual-title", "manual-company", "manual-description", "manual-url"):
        assert f'id="{field}"' in html
    assert 'value="search" checked' in html
    assert 'value="manual"' in html
    assert 'id="manual-match"' in html
    assert 'id="manual-history"' in html
    assert 'id="manual-resolve"' in html
    assert '"/jobs/resolve-url"' in script
    assert '"/jobs/history"' in script
    assert '"/jobs/manual"' in script
    assert '"/jobs/match"' in script
    assert '"/drafts/generate"' in script


def test_match_card():
    public = TestClient(app, base_url="http://localhost")
    script = public.get("/ui/app.js").text
    assert '"/jobs/match"' in script
    assert "Cobertura de evidências" in script
    assert 'list(panel, "Atendidos"' in script
    assert 'list(panel, "Lacunas"' in script
