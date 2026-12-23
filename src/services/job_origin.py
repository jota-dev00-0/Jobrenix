import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal

from infra.sources.base import JobSourceResult
from services.job_analyzer import extract_from_headings


@dataclass
class JobOrigin:
    publisher: str | None
    published_at: datetime | None
    date_precision: Literal["exact", "updated", "approximate"] | None
    apply_url: str


def extract_requirements(description: str | None) -> list[str]:
    return extract_from_headings(description or "").required_skills


def parse_date(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        date = datetime.fromisoformat(value.strip())
    except ValueError:
        return None
    return date if date.tzinfo else date.replace(tzinfo=UTC)


def extract_job_origin(result: JobSourceResult, *, collected_at: datetime) -> JobOrigin:
    meta = result.raw_metadata
    origin = JobOrigin(None, parse_date(result.posted_at), None, str(result.source_url))
    if result.source == "serpapi":
        options = [
            o
            for o in meta.get("apply_options") or []
            if isinstance(o, dict) and str(o.get("link")).startswith(("http://", "https://"))
        ]
        via = meta.get("via") or (options[0].get("title") if options else None)
        if via:
            origin.publisher = re.sub(r"^via\s+", "", str(via).strip(), flags=re.I)
        for option in options:
            title = str(option.get("title")).lower()
            if (
                "company" in title
                or "empresa" in title
                or (result.company and result.company.lower() in title)
            ):
                origin.apply_url = option["link"]
                break
        match = re.fullmatch(
            r"(?:há )?(\d{1,4}) (dia|day|hora|hour|semana|week)s?(?: ago)?",
            result.posted_at or "",
            re.I,
        )
        if match:
            hours = {"dia": 24, "day": 24, "hora": 1, "hour": 1, "semana": 168, "week": 168}
            origin.published_at = collected_at - timedelta(
                hours=int(match[1]) * hours[match[2].lower()]
            )
            origin.date_precision = "approximate"
    elif result.source == "jooble":
        origin.publisher = meta.get("source_site")
        if origin.published_at:
            origin.date_precision = "updated"
    elif result.source == "tavily":
        origin.publisher = result.source_url.host
    elif result.source == "radar_empregos":
        origin.publisher = meta.get("source")
        for key in ("published_at", "date_posted", "when"):
            origin.published_at = origin.published_at or parse_date(meta.get(key))
    if origin.published_at and not origin.date_precision:
        origin.date_precision = "exact"
    return origin
