from __future__ import annotations

import httpx
from pydantic import HttpUrl

from core.config import Settings, load_settings
from infra.sources.base import JobSearchQuery, JobSourceResult


class JoobleSource:
    """Fast job search via Jooble API (short snippet, low latency)."""

    name = "jooble"

    def __init__(
        self,
        api_key: str | None = None,
        transport: httpx.BaseTransport | None = None,
        settings: Settings | None = None,
    ):
        self.settings = settings or load_settings()
        self.api_key = api_key if api_key is not None else self.settings.jooble_api_key
        self._transport = transport

    def configured(self) -> bool:
        return bool(self.api_key)

    def _domain(self) -> str:
        domain = getattr(self.settings, "jooble_domain", None) or "br.jooble.org"
        value = str(domain).strip().rstrip("/")
        if "://" in value:
            value = value.split("://", 1)[1]
        return value.split("/", 1)[0]

    def search(self, query: JobSearchQuery) -> list[JobSourceResult]:
        keywords = " ".join(
            [query.role, *[t for t in query.technologies if t], query.seniority or ""]
        ).strip()
        payload: dict[str, object] = {
            "keywords": keywords,
            "location": query.location or "",
            "page": 1,
            "ResultOnPage": min(max(query.limit, 1), 50),
        }
        with httpx.Client(timeout=20.0, transport=self._transport) as client:
            resp = client.post(
                f"https://{self._domain()}/api/{self.api_key}",
                json=payload,
                headers={"Content-Type": "application/json", "Accept": "application/json"},
            )
            resp.raise_for_status()
            data = resp.json()

        results: list[JobSourceResult] = []
        for item in data.get("jobs", []) or []:
            link = item.get("link")
            title = item.get("title")
            if not link or not title:
                continue
            snippet = (item.get("snippet") or "").strip() or None
            description = snippet
            results.append(
                JobSourceResult(
                    source=self.name,
                    source_url=HttpUrl(str(link)),
                    title=str(title).strip(),
                    company=(str(item["company"]).strip() or None) if item.get("company") else None,
                    location=(
                        (str(item["location"]).strip() or None)
                        if item.get("location")
                        else query.location
                    ),
                    description=description,
                    posted_at=item.get("updated"),
                    raw_metadata={
                        "provider": "jooble",
                        "partial_description": True,
                        "apply_url": str(link),
                        "jooble_id": item.get("id"),
                        "type": item.get("type"),
                        "salary": item.get("salary"),
                        "source_site": item.get("source"),
                        "snippet": snippet,
                    },
                )
            )
        return results[: query.limit]
