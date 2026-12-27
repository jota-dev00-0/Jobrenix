"""Job source adapters owned by the independent service."""

import hashlib
import os
from datetime import UTC, datetime
from typing import Literal, cast

import httpx
from pydantic import HttpUrl

from .dates import normalize_date
from .models import Job
from .requirements import extract_requirements
from .search import SearchPage, SearchSource


def make_job(item: dict, *, source: str, workspace_id: str, collected_at: datetime) -> Job | None:
    title = str(item.get("title") or "").strip()
    url = str(item.get("url") or "").strip()
    if not title or not url.startswith("https://"):
        return None
    key = hashlib.sha256(f"{workspace_id}|{source}|{url}".encode()).hexdigest()[:32]
    description = str(item.get("description") or "").strip() or None
    date, precision = normalize_date(item.get("posted_at"), collected_at=collected_at)
    requirements = extract_requirements(description or "")
    return Job(
        id=key,
        workspace_id=workspace_id,
        source=source,
        source_url=HttpUrl(url),
        collected_at=collected_at,
        title=title,
        company=item.get("company"),
        location=item.get("location"),
        description=description,
        requirements=requirements.required,
        dedupe_key=key,
        published_at=date,
        date_precision=cast(Literal["exact", "approximate", "updated"] | None, precision),
        raw_metadata={"partial_description": bool(item.get("partial"))},
    )


def build_sources(
    *,
    role: str,
    workspace_id: str,
    location: str | None,
    limit: int,
    selected: list[str] | None = None,
    transport: httpx.BaseTransport | None = None,
) -> list[SearchSource]:
    names = set(selected or ("serpapi", "jooble", "radar_empregos", "tavily"))
    sources = []
    now = datetime.now(UTC)

    def request(method: str, url: str, **kwargs):
        with httpx.Client(timeout=20, transport=transport) as client:
            response = client.request(method, url, **kwargs)
            response.raise_for_status()
            return response.json()

    def source(name, credential, fetch, *, pagination=False, time_range=False):
        if name in names and credential:
            sources.append(SearchSource(name, fetch, pagination, time_range))

    serp_key = os.environ.get("SERPAPI_API_KEY")

    def serp(page, days):
        params = {
            "engine": "google_jobs",
            "q": role,
            "api_key": serp_key,
            "hl": "pt",
            "gl": "br",
            "num": limit,
        }
        if location:
            params["location"] = location
        data = request("GET", "https://serpapi.com/search.json", params=params)
        rows = []
        for row in data.get("jobs_results", []):
            options = row.get("apply_options") or []
            link = next((option.get("link") for option in options if option.get("link")), None)
            detected = row.get("detected_extensions") or {}
            rows.append(
                {
                    "title": row.get("title"),
                    "url": link or row.get("share_link"),
                    "company": row.get("company_name"),
                    "location": row.get("location"),
                    "description": row.get("description"),
                    "posted_at": detected.get("posted_at"),
                }
            )
        return SearchPage(
            [
                job
                for row in rows
                if (
                    job := make_job(
                        row, source="serpapi", workspace_id=workspace_id, collected_at=now
                    )
                )
            ]
        )

    source("serpapi", serp_key, serp)

    jooble_key = os.environ.get("JOOBLE_API_KEY")

    def jooble(page, days):
        domain = os.environ.get("JOOBLE_DOMAIN", "br.jooble.org")
        data = request(
            "POST",
            f"https://{domain}/api/{jooble_key}",
            json={
                "keywords": role,
                "location": location or "",
                "page": page,
                "ResultOnPage": min(limit, 50),
            },
        )
        rows = [
            {
                "title": row.get("title"),
                "url": row.get("link"),
                "company": row.get("company"),
                "location": row.get("location"),
                "description": row.get("snippet"),
                "posted_at": row.get("updated"),
                "partial": True,
            }
            for row in data.get("jobs", [])
        ]
        jobs = [
            job
            for row in rows
            if (job := make_job(row, source="jooble", workspace_id=workspace_id, collected_at=now))
        ]
        return SearchPage(jobs, has_more=len(rows) >= min(limit, 50))

    source("jooble", jooble_key, jooble, pagination=True)

    radar_url = os.environ.get("RADAR_BASE_URL", "https://radardeempregos.com").rstrip("/")

    def radar(page, days):
        data = request(
            "GET",
            f"{radar_url}/api/portal/jobs",
            params={
                "q": role,
                "page": page,
                "limit": min(limit, 50),
                "sort": "recentes",
            },
        )
        rows = [
            {
                "title": row.get("title"),
                "url": row.get("url"),
                "company": row.get("company"),
                "location": row.get("location"),
                "description": row.get("description"),
                "posted_at": row.get("published_at") or row.get("date_posted") or row.get("when"),
            }
            for row in data.get("items", [])
        ]
        jobs = [
            job
            for row in rows
            if (
                job := make_job(
                    row, source="radar_empregos", workspace_id=workspace_id, collected_at=now
                )
            )
        ]
        return SearchPage(jobs, has_more=len(rows) >= min(limit, 50))

    source("radar_empregos", radar_url, radar, pagination=True)

    tavily_key = os.environ.get("TAVILY_API_KEY")

    def tavily(page, days):
        payload = {
            "api_key": tavily_key,
            "query": " ".join(filter(None, (role, location))),
            "max_results": min(limit, 20),
        }
        if days:
            payload["time_range"] = "day" if days == 1 else "week" if days <= 7 else "month"
        data = request("POST", "https://api.tavily.com/search", json=payload)
        rows = [
            {
                "title": row.get("title"),
                "url": row.get("url"),
                "description": row.get("content"),
                "posted_at": row.get("published_date"),
            }
            for row in data.get("results", [])
        ]
        return SearchPage(
            [
                job
                for row in rows
                if (
                    job := make_job(
                        row, source="tavily", workspace_id=workspace_id, collected_at=now
                    )
                )
            ]
        )

    source("tavily", tavily_key, tavily, time_range=True)
    return sources
