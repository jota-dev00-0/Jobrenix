from __future__ import annotations

from typing import Any

import httpx
from pydantic import HttpUrl

from core.config import Settings, load_settings
from infra.sources.base import JobSearchQuery, JobSourceResult


def _clean_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = " ".join(value.split()).strip()
    return cleaned or None


def _highlights(item: dict[str, Any]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    blocks = item.get("job_highlights")
    if isinstance(blocks, list):
        for block in blocks:
            if not isinstance(block, dict) or not isinstance(block.get("items"), list):
                continue
            title = _clean_text(block.get("title")) or "Highlights"
            values = [v.strip() for v in block["items"] if isinstance(v, str) and v.strip()]
            if values:
                groups.setdefault(title, []).extend(values)
    return groups


def _build_description(item: dict[str, Any], groups: dict[str, list[str]]) -> str | None:
    parts: list[str] = []
    description = item.get("description")
    if isinstance(description, str) and description.strip():
        parts.append(description.strip())
    for title, values in groups.items():
        parts.append(f"{title}:\n" + "\n".join(values))

    detected = item.get("detected_extensions") or {}
    if isinstance(detected, dict):
        extras: list[str] = []
        for key in ("salary", "schedule_type", "work_from_home"):
            value = detected.get(key)
            if isinstance(value, bool):
                if value and key == "work_from_home":
                    extras.append("work from home")
                continue
            text = _clean_text(str(value)) if value is not None else None
            if text:
                extras.append(text)
        if extras:
            parts.append("Details: " + ", ".join(extras))

    if not parts:
        return None
    # keep rich content but bounded
    return "\n".join(parts)[:8000]


def _pick_apply_link(item: dict[str, Any]) -> str | None:
    apply_options = item.get("apply_options") or []
    if isinstance(apply_options, list):
        for option in apply_options:
            if isinstance(option, dict):
                link = option.get("link")
                if isinstance(link, str) and link.startswith(("http://", "https://")):
                    return link
    for key in ("share_link", "link"):
        value = item.get(key)
        if isinstance(value, str) and value.startswith(("http://", "https://")):
            return value
    return None


class SerpApiJobsSource:
    """Descriptive job search via SerpAPI Google Jobs."""

    name = "serpapi"

    def __init__(
        self,
        api_key: str | None = None,
        transport: httpx.BaseTransport | None = None,
        settings: Settings | None = None,
    ):
        self.settings = settings or load_settings()
        self.api_key = api_key if api_key is not None else self.settings.serpapi_api_key
        self._transport = transport

    def configured(self) -> bool:
        return bool(self.api_key)

    def search(self, query: JobSearchQuery) -> list[JobSourceResult]:
        q_parts = [query.role, *[t for t in query.technologies if t]]
        if query.seniority:
            q_parts.append(query.seniority)
        if query.work_model:
            q_parts.append(query.work_model)
        params: dict[str, Any] = {
            "engine": self.settings.serpapi_engine,
            "q": " ".join(p for p in q_parts if p).strip(),
            "api_key": self.api_key,
            "hl": self.settings.serpapi_hl,
            "gl": self.settings.serpapi_gl,
        }
        if query.location:
            params["location"] = query.location

        with httpx.Client(timeout=30.0, transport=self._transport) as client:
            resp = client.get("https://serpapi.com/search.json", params=params)
            resp.raise_for_status()
            data = resp.json()

        results: list[JobSourceResult] = []
        for item in data.get("jobs_results", []) or []:
            if not isinstance(item, dict):
                continue
            title = _clean_text(item.get("title"))
            link = _pick_apply_link(item)
            if not title or not link:
                continue
            groups = _highlights(item)
            description = _build_description(item, groups)
            detected = (
                item.get("detected_extensions")
                if isinstance(item.get("detected_extensions"), dict)
                else {}
            )
            posted_at = detected.get("posted_at") if isinstance(detected, dict) else None
            results.append(
                JobSourceResult(
                    source=self.name,
                    source_url=HttpUrl(link),
                    title=title,
                    company=_clean_text(item.get("company_name")),
                    location=_clean_text(item.get("location")) or query.location,
                    description=description,
                    posted_at=_clean_text(str(posted_at)) if posted_at else None,
                    raw_metadata={
                        "provider": "serpapi",
                        "job_highlights": {k.lower(): v for k, v in groups.items()},
                        "via": _clean_text(item.get("via")),
                        "job_id": item.get("job_id"),
                        "share_link": item.get("share_link"),
                        "apply_options": item.get("apply_options") or [],
                        "detected_extensions": detected,
                        "extensions": item.get("extensions"),
                    },
                )
            )
            if len(results) >= query.limit:
                break
        return results
