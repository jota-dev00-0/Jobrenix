from datetime import UTC, datetime

from job_service.models import Job
from job_service.url_lookup import find_indexed_url


def test_indexed_url_preview(repository):
    repository.save(
        Job(
            id="existing",
            workspace_id="one",
            source="search",
            title="Dev",
            company="Example",
            description="Python",
            collected_at=datetime.now(UTC),
            dedupe_key="existing",
            source_url="https://example.org/job",
        )
    )
    preview = find_indexed_url(
        repository, workspace_id="one", url="https://EXAMPLE.org/job/#details"
    )
    assert preview["id"] == "existing"
    assert preview["description"] == "Python"
    assert find_indexed_url(repository, workspace_id="other", url="https://example.org/job") is None
    assert len(repository.list_jobs(workspace_id="one")) == 1


def test_resolve_url_contract(repository):
    from fastapi.testclient import TestClient
    from job_service.app import create_app

    repository.save(
        Job(
            id="indexed",
            workspace_id="one",
            source="search",
            title="Dev",
            collected_at=datetime.now(UTC),
            dedupe_key="indexed",
            source_url="https://example.org/job",
        )
    )
    client = TestClient(
        create_app(api_key="test-key", repository=repository),
        headers={"Authorization": "Bearer test-key"},
    )
    indexed = client.post(
        "/v1/jobs/resolve-url",
        json={
            "workspace_id": "one",
            "url": "https://example.org/job",
        },
    ).json()
    assert indexed["status"] == "indexed" and indexed["preview"]["id"] == "indexed"
    assert (
        client.post(
            "/v1/jobs/resolve-url",
            json={
                "workspace_id": "other",
                "url": "https://example.org/job",
            },
        ).json()["status"]
        == "no_data"
    )
    blocked = client.post(
        "/v1/jobs/resolve-url",
        json={
            "workspace_id": "one",
            "url": "https://www.linkedin.com/jobs/1",
        },
    ).json()
    assert blocked == {
        "status": "blocked",
        "reason": "Cole a descrição da vaga deste site",
        "preview": None,
    }
    assert len(repository.list_jobs(workspace_id="one")) == 1
