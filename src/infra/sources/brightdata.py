from __future__ import annotations

import httpx

from core.config import load_settings
from infra.sources.base import JobSearchQuery, JobSourceResult


class BrightDataSource:
    name = "brightdata"

    def __init__(self, api_key: str | None = None, transport: httpx.BaseTransport | None = None):
        settings = load_settings()
        self.api_key = api_key if api_key is not None else settings.brightdata_api_key
        self._transport = transport

    def configured(self) -> bool:
        return bool(self.api_key)

    def search(self, query: JobSearchQuery) -> list[JobSourceResult]:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        params = {"q": query.role, "location": query.location, "limit": query.limit}
        with httpx.Client(timeout=20.0, transport=self._transport) as client:
            resp = client.get(
                "https://brightdata.local/jobs/search", headers=headers, params=params
            )
            resp.raise_for_status()
            data = resp.json()
        results = []
        for item in data.get("jobs", []):
            if not item.get("url") or not item.get("title"):
                continue
            results.append(
                JobSourceResult(
                    source=self.name,
                    source_url=item["url"],
                    title=item["title"],
                    company=item.get("company"),
                    location=item.get("location") or query.location,
                    description=item.get("description"),
                    posted_at=item.get("posted_at"),
                    raw_metadata={"provider": "brightdata"},
                )
            )
        return results
