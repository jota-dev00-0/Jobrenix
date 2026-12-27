from fastapi.testclient import TestClient
from job_service.app import create_app


def test_match_contract(repository):
    with TestClient(
        create_app(api_key="test-key", repository=repository),
        headers={"Authorization": "Bearer test-key"},
    ) as client:
        created = client.post(
            "/v1/jobs/manual",
            json={
                "workspace_id": "one",
                "title": "Dev",
                "company": "Example",
                "description": "Requisitos:\n- Java\nDiferenciais:\n- Docker",
            },
        )
        identity = created.json()["job_id"]
        matched = client.post(
            "/v1/jobs/match",
            json={
                "workspace_id": "one",
                "job_id": identity,
                "evidence": ["JavaScript", "Docker"],
            },
        )
        assert matched.status_code == 200
        result = matched.json()["assessment"]
        assert result["coverage"] == 0.2
        assert [x["requirement"] for x in result["matched"]] == ["Docker"]
        assert [x["requirement"] for x in result["gaps"]] == ["Java"]
        assert result["score_label"] == "Cobertura de evidências"
        assert (
            client.post(
                "/v1/jobs/match",
                json={
                    "workspace_id": "other",
                    "job_id": identity,
                    "evidence": ["Java"],
                },
            ).status_code
            == 404
        )
