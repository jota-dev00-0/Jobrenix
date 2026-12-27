from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

from core.config import load_settings


class JobServiceError(Exception):
    def __init__(self, status_code: int, detail: Any):
        self.status_code = status_code
        self.detail = detail
        super().__init__("Job service request failed")


class JobServiceClient:
    def __init__(
        self,
        base_url: str,
        api_key: str | None,
        *,
        timeout: float = 10.0,
        transport: httpx.BaseTransport | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.transport = transport

    def request(self, method: str, path: str, *, params=None, json=None) -> dict[str, Any]:
        if not self.api_key:
            raise JobServiceError(503, "Serviço de vagas não configurado")
        try:
            with httpx.Client(
                base_url=self.base_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=self.timeout,
                follow_redirects=False,
                transport=self.transport,
            ) as client:
                response = client.request(method, path, params=params, json=json)
            if response.status_code in {404, 409, 422}:
                payload = response.json()
                raise JobServiceError(
                    response.status_code, payload.get("detail", "Dados inválidos")
                )
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict):
                raise ValueError("Invalid response")
            return data
        except (httpx.HTTPError, ValueError, AttributeError) as exc:
            raise JobServiceError(503, "Serviço de vagas indisponível. Tente novamente.") from exc

    def analyze(self, *, workspace_id: str, job_id: str) -> dict[str, Any]:
        return self.request(
            "GET",
            f"/v1/jobs/{quote(job_id, safe='')}/analysis",
            params={"workspace_id": workspace_id},
        )

    def discover(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.request("POST", "/v1/jobs/discover", json=payload)

    def reorder(self, *, workspace_id: str, search_id: str, mode: str) -> dict[str, Any]:
        return self.request(
            "GET",
            f"/v1/jobs/search-session/{quote(search_id, safe='')}",
            params={"workspace_id": workspace_id, "mode": mode},
        )

    def resolve_url(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.request("POST", "/v1/jobs/resolve-url", json=payload)

    def match(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.request("POST", "/v1/jobs/match", json=payload)

    def create_manual(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.request("POST", "/v1/jobs/manual", json=payload)

    def get(self, *, workspace_id: str, job_id: str) -> dict[str, Any] | None:
        try:
            return self.request(
                "GET", f"/v1/jobs/{quote(job_id, safe='')}", params={"workspace_id": workspace_id}
            )["job"]
        except JobServiceError as exc:
            if exc.status_code == 404:
                return None
            raise

    def list_jobs(self, *, workspace_id: str, history: bool = False) -> list[dict[str, Any]]:
        return self.request(
            "GET",
            "/v1/jobs/history" if history else "/v1/jobs",
            params={"workspace_id": workspace_id},
        )["jobs"]


def build_job_service_client() -> JobServiceClient:
    settings = load_settings()
    return JobServiceClient(
        settings.job_service_base_url,
        settings.job_service_api_key,
        timeout=settings.job_service_timeout_seconds,
    )
