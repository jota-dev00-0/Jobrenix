from __future__ import annotations

from urllib.parse import urlsplit

import httpx

from core.config import load_settings
from infra.sources.base import JobSearchQuery, JobSourceResult


class TavilySource:
    name = "tavily"

    def __init__(self, api_key: str | None = None, transport: httpx.BaseTransport | None = None):
        settings = load_settings()
        self.api_key = api_key if api_key is not None else settings.tavily_api_key
        self._transport = transport

    def configured(self) -> bool:
        return bool(self.api_key)

    def search(self, query: JobSearchQuery) -> list[JobSourceResult]:
        payload: dict[str, object] = {
            "api_key": self.api_key,
            "query": " ".join(
                [
                    query.role,
                    query.location or "",
                    query.seniority or "",
                    " ".join(query.technologies),
                ]
            ).strip(),
            "max_results": query.limit,
            "include_domains": [],
        }
        with httpx.Client(timeout=20.0, transport=self._transport) as client:
            resp = client.post("https://api.tavily.com/search", json=payload)
            resp.raise_for_status()
            data = resp.json()
        results = []
        for item in data.get("results", []):
            url = item.get("url")
            title = item.get("title")
            if not url or not title:
                continue
            results.append(
                JobSourceResult(
                    source=self.name,
                    source_url=url,
                    title=title,
                    company=None,
                    location=query.location,
                    description=item.get("content"),
                    posted_at=item.get("published_date"),
                    raw_metadata={"score": item.get("score"), "publisher": urlsplit(url).hostname},
                )
            )
        return results
