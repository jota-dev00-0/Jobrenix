import pytest
from fastapi.testclient import TestClient
from job_service.app import create_app


@pytest.fixture
def client(repository):
    with TestClient(
        create_app(api_key="test-key", repository=repository),
        headers={"Authorization": "Bearer test-key"},
    ) as client:
        yield client


def test_manual_job_lifecycle(client, repository):
    response = client.post(
        "/v1/jobs/manual",
        json={
            "workspace_id": "one",
            "title": " Dev ",
            "company": " Example ",
            "description": " Requisitos: Python ",
        },
    )
    assert response.status_code == 201
    data = response.json()
    identity = data["job_id"]
    assert data["job"]["source_url"] is None
    assert data["job"]["title"] == "Dev"
    assert data["job"]["company"] == "Example"
    assert data["job"]["description"] == "Requisitos: Python"
    assert data["job"]["source"] == "manual"
    assert repository.get(workspace_id="one", job_id=identity).id == identity
    assert client.get("/v1/jobs", params={"workspace_id": "one"}).json() == {"jobs": []}
    history = client.get("/v1/jobs/history", params={"workspace_id": "one"}).json()
    assert [job["id"] for job in history["jobs"]] == [identity]
    assert (
        client.get(f"/v1/jobs/{identity}", params={"workspace_id": "one"}).json()["job"]
        == data["job"]
    )
    assert client.get(f"/v1/jobs/{identity}", params={"workspace_id": "two"}).status_code == 404
    assert client.get("/v1/jobs/history", params={"workspace_id": "two"}).json() == {"jobs": []}
    for field in ("title", "company", "description"):
        invalid = {
            "workspace_id": "one",
            "title": "Dev",
            "company": "Example",
            "description": "Python",
        }
        invalid[field] = "  "
        rejected = client.post("/v1/jobs/manual", json=invalid)
        assert rejected.status_code == 422
        assert any(error["loc"][-1] == field for error in rejected.json()["detail"])
    assert len(repository.list_jobs(workspace_id="one")) == 1


def test_manual_job_url_is_optional_and_validated(client):
    payload = {"workspace_id": "one", "title": "Dev", "company": "Example", "description": "Python"}
    rejected = client.post("/v1/jobs/manual", json={**payload, "source_url": "file:///etc/passwd"})
    assert rejected.status_code == 422
    saved = client.post(
        "/v1/jobs/manual", json={**payload, "source_url": "https://example.org/job"}
    )
    assert saved.status_code == 201
    assert saved.json()["job"]["source_url"] == "https://example.org/job"
