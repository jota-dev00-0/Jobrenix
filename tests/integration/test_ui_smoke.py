from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_index_served() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "AI Career Agent" in response.text


def test_ui_assets_served() -> None:
    for asset in ("/ui/app.js", "/ui/styles.css"):
        response = client.get(asset)
        assert response.status_code == 200
        assert response.text


def test_jobs_list_endpoint_contract() -> None:
    response = client.get("/api/jobs/list?workspace_id=default")
    assert response.status_code == 200
    data = response.json()
    assert "jobs" in data


def test_jobs_search_endpoint_contract() -> None:
    response = client.get("/api/jobs/search?workspace_id=default&title=python")
    assert response.status_code == 200
    data = response.json()
    assert "jobs" in data


def test_drafts_generate_endpoint_contract() -> None:
    response = client.post(
        "/api/drafts/generate", json={"profile_id": "p1", "job_id": "j1"}
    )
    assert response.status_code != 500


def test_applications_approve_endpoint_contract() -> None:
    response = client.post("/api/applications/approve", json={"draft_id": "d1"})
    assert response.status_code == 200