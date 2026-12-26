import json

import httpx
import pytest

from infra.job_service_client import JobServiceClient, JobServiceError


def test_job_service_client():
    def handle(request):
        assert request.headers["authorization"] == "Bearer internal-secret"
        assert request.extensions["timeout"]["read"] == 2.0
        if request.method == "POST":
            assert request.url.path == "/v1/jobs/manual"
            assert json.loads(request.content) == {
                "workspace_id": "one",
                "title": "Dev",
                "company": "Example",
                "description": "Python",
            }
            return httpx.Response(201, json={"job_id": "manual-1", "job": {"id": "manual-1"}})
        assert request.url.params["workspace_id"] == "one"
        if request.url.path.endswith("missing"):
            return httpx.Response(404, json={"detail": "Job not found"})
        if request.url.path.endswith("history"):
            return httpx.Response(200, json={"jobs": [{"id": "manual-1"}]})
        return httpx.Response(200, json={"job": {"id": "manual-1", "workspace_id": "one"}})

    client = JobServiceClient(
        "http://jobs:8001", "internal-secret", timeout=2, transport=httpx.MockTransport(handle)
    )
    assert (
        client.create_manual(
            {"workspace_id": "one", "title": "Dev", "company": "Example", "description": "Python"}
        )["job_id"]
        == "manual-1"
    )
    assert client.get(workspace_id="one", job_id="manual-1") == {
        "id": "manual-1",
        "workspace_id": "one",
    }
    assert client.get(workspace_id="one", job_id="missing") is None
    assert client.list_jobs(workspace_id="one", history=True) == [{"id": "manual-1"}]


@pytest.mark.parametrize("failure", ["timeout", "connection", "server", "auth", "redirect", "json"])
def test_service_failure_is_controlled(failure):
    def handle(request):
        if failure == "timeout":
            raise httpx.ReadTimeout("internal details")
        if failure == "connection":
            raise httpx.ConnectError("internal details")
        if failure == "json":
            return httpx.Response(200, text="not json")
        return httpx.Response({"server": 500, "auth": 401, "redirect": 302}[failure])

    client = JobServiceClient("http://jobs:8001", "secret", transport=httpx.MockTransport(handle))
    with pytest.raises(JobServiceError) as raised:
        client.get(workspace_id="one", job_id="job")
    assert raised.value.status_code == 503
    assert raised.value.detail == "Serviço de vagas indisponível. Tente novamente."


def test_service_validation_error_preserves_fields():
    errors = [{"loc": ["body", "title"], "msg": "Field required"}]
    client = JobServiceClient(
        "http://jobs:8001",
        "secret",
        transport=httpx.MockTransport(
            lambda request: httpx.Response(422, json={"detail": errors}),
        ),
    )
    with pytest.raises(JobServiceError) as raised:
        client.create_manual({})
    assert raised.value.status_code == 422
    assert raised.value.detail == errors
