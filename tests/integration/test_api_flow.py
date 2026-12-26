from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app, base_url="http://localhost")


def test_profiles_import():
    response = client.post("/api/profiles/import", json={"file_path": "/tmp/test"})
    assert response.status_code == 422


def test_jobs_analyze():
    response = client.post("/api/jobs/analyze", json={"job_id": "j1"})
    assert response.status_code != 500


def test_drafts_generate():
    response = client.post("/api/drafts/generate", json={"profile_id": "p1", "job_id": "j1"})
    assert response.status_code != 500


def test_applications_approve():
    response = client.post("/api/applications/approve", json={"draft_id": "d1"})
    assert response.status_code != 500


def test_preview_returns_real_pdf(tmp_path, monkeypatch):
    from api import routes_exports
    from domain.models import ResumeContent, ResumeDraft
    from services.exporters.pdf_exporter import export_pdf

    draft = ResumeDraft(
        id="preview",
        workspace_id="demo",
        profile_version=1,
        job_id="j",
        skill_name="resume",
        skill_version_hash="abc",
        approved=True,
        content=ResumeContent(summary="Teste"),
    )
    path = export_pdf(draft, tmp_path / "teste.pdf")
    monkeypatch.setattr(routes_exports, "_export_path", lambda *args, **kwargs: path)
    response = client.get("/api/exports/preview/preview?fmt=pdf")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF") and response.content == path.read_bytes()
