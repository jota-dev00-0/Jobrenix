from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)



def test_profiles_import():
    response = client.post("/api/profiles/import", json={"file_path": "/tmp/test"})
    assert response.status_code != 500


def test_jobs_analyze():
    response = client.post("/api/jobs/analyze", json={"job_id": "j1"})
    assert response.status_code != 500


def test_drafts_generate():
    response = client.post("/api/drafts/generate", json={"profile_id": "p1", "job_id": "j1"})
    assert response.status_code != 500


def test_applications_approve():
    response = client.post("/api/applications/approve", json={"draft_id": "d1"})
    assert response.status_code != 500
