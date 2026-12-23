from __future__ import annotations

import time
from typing import Any

import httpx
from pydantic import HttpUrl

from core.config import Settings, load_settings
from infra.sources.base import JobSearchQuery, JobSourceResult
from services.job_origin import parse_date


class RadarEmpregosSource:
    name = "radar_empregos"

    def __init__(
        self,
        transport: httpx.BaseTransport | None = None,
        settings: Settings | None = None,
    ):
        self.settings = settings or load_settings()
        self.base_url = self.settings.radar_base_url.rstrip("/")
        self._transport = transport

    def configured(self) -> bool:
        return bool(self.base_url)

    def search(self, query: JobSearchQuery) -> list[JobSourceResult]:
        params: dict[str, Any] = {
            "q": query.role,
            "limit": min(max(query.limit, 1), 50),
            "page": 1,
            "sort": "recentes",
        }
        technologies = [item.strip() for item in query.technologies if item.strip()]
        if technologies:
            params["stack"] = ",".join(technologies)
        if query.seniority:
            params["senioridade"] = query.seniority
        if query.work_model:
            params["modelo"] = query.work_model
        if query.location:
            location = query.location.strip()
            if len(location) == 2 and location.isalpha():
                params["uf"] = location.upper()
            else:
                params["q"] = f"{query.role} {location}".strip()

        with httpx.Client(timeout=20.0, transport=self._transport) as client:
            resp = client.get(
                f"{self.base_url}/api/portal/jobs",
                params=params,
                headers={"Accept": "application/json"},
            )
            resp.raise_for_status()
            data = resp.json()

        items = data.get("items") or []
        results: list[JobSourceResult] = []
        detail_count = (
            min(len(items), min(query.limit, 10)) if self.settings.radar_fetch_details else 0
        )
        for index, item in enumerate(items):
            detail = self._fetch_detail(item, index=index) if index < detail_count else {}
            results.append(self._map_result(item, detail=detail, query=query))
        return results

    def detail(self, job_id: str | int) -> dict[str, Any]:
        return self._fetch_detail({"id": job_id}, index=0)

    def _fetch_detail(self, item: dict[str, Any], *, index: int) -> dict[str, Any]:
        job_id = item.get("id")
        if job_id is None:
            return {}
        if index and self.settings.radar_request_delay_seconds > 0:
            time.sleep(self.settings.radar_request_delay_seconds)
        with httpx.Client(timeout=20.0, transport=self._transport) as client:
            resp = client.get(
                f"{self.base_url}/api/portal/jobs/{job_id}",
                headers={"Accept": "application/json"},
            )
            if resp.status_code >= 500:
                return {}
            resp.raise_for_status()
            data = resp.json()
        return data if isinstance(data, dict) else {}

    @staticmethod
    def _map_result(
        item: dict[str, Any], *, detail: dict[str, Any], query: JobSearchQuery
    ) -> JobSourceResult:
        url = item.get("url") or detail.get("url")
        title = item.get("title") or detail.get("title")
        if not url or not title:
            raise ValueError("Radar job without title or url")
        description = detail.get("description") or item.get("description")
        skills = item.get("skills") or detail.get("skills") or []
        if skills and not description:
            description = "Skills: " + ", ".join(str(skill) for skill in skills)
        posted_at = next(
            (
                row[key]
                for row in (detail, item)
                for key in ("published_at", "date_posted", "when")
                if parse_date(row.get(key))
            ),
            None,
        )
        status = detail.get("status") or item.get("status")
        metadata = {
            "provider": "radar",
            "radar_id": item.get("id"),
            "status": status if posted_at or status in ("closed", "expired", "inactive") else None,
            "seniority": item.get("seniority") or detail.get("seniority"),
            "work_model": item.get("work_model") or detail.get("work_model"),
            "skills": skills,
            "quality_score": item.get("quality_score") or detail.get("quality_score"),
            "salary": item.get("salary") or detail.get("salary"),
            "source": item.get("source") or detail.get("source"),
            "captured_at": item.get("captured_at") or detail.get("captured_at"),
        }
        return JobSourceResult(
            source="radar_empregos",
            source_url=HttpUrl(str(url)),
            title=str(title).strip(),
            company=item.get("company") or detail.get("company"),
            location=item.get("location") or detail.get("location") or query.location,
            description=description,
            posted_at=posted_at,
            raw_metadata=metadata,
        )
