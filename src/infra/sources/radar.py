from __future__ import annotations

import httpx

from core.config import load_settings
from infra.sources.base import JobSearchQuery, JobSourceResult


class RadarEmpregosSource:
    name = "radar_empregos"

    def __init__(self, api_key: str | None = None, transport: httpx.BaseTransport | None = None):
        settings = load_settings()
        self.api_key = api_key if api_key is not None else settings.radar_api_key
        self._transport = transport

    def configured(self) -> bool:
        return bool(self.api_key)

    def search(self, query: JobSearchQuery) -> list[JobSourceResult]:
        headers = {"X-API-Key": str(self.api_key)}
        params = {"cargo": query.role, "local": query.location, "limite": query.limit}
        with httpx.Client(timeout=20.0, transport=self._transport) as client:
            resp = client.get(
                "https://api.radardeempregos.local/vagas", headers=headers, params=params
            )
            resp.raise_for_status()
            data = resp.json()
        results = []
        for item in data.get("vagas", []):
            url = item.get("url")
            title = item.get("titulo")
            if not url or not title:
                continue
            results.append(
                JobSourceResult(
                    source=self.name,
                    source_url=url,
                    title=title,
                    company=item.get("empresa"),
                    location=item.get("local") or query.location,
                    description=item.get("descricao"),
                    posted_at=item.get("publicada_em"),
                    raw_metadata={"provider": "radar"},
                )
            )
        return results
