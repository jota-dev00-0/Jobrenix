from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from .date_filter import filter_publication
from .models import Job
from .repository import JobRepository


@dataclass
class SearchPage:
    jobs: list[Job]
    has_more: bool = False


@dataclass
class SearchSource:
    name: str
    fetch: Callable[[int, int | None], SearchPage]
    supports_pagination: bool = False
    supports_time_range: bool = False


def search_jobs(
    repository: JobRepository,
    *,
    workspace_id: str,
    sources: list[SearchSource],
    limit: int,
    days: int | None = None,
    hide_unknown: bool = False,
    now: datetime | None = None,
) -> dict:
    if not 1 <= limit <= 50:
        raise ValueError("Limite inválido")
    found: list[Job] = []
    discarded = 0
    statuses = []
    for source in sources:
        page_number = 1
        source_count = 0
        try:
            while len(found) < limit:
                page = source.fetch(page_number, days if source.supports_time_range else None)
                scoped = [job for job in page.jobs if job.workspace_id == workspace_id]
                accepted, removed = filter_publication(
                    scoped, days=days, hide_unknown=hide_unknown, now=now
                )
                discarded += removed
                for job in accepted:
                    if len(found) >= limit:
                        break
                    saved = repository.save(job)
                    found.append(saved)
                    source_count += 1
                if not source.supports_pagination or not page.has_more:
                    break
                page_number += 1
            statuses.append(
                {"source": source.name, "status": "success", "results_count": source_count}
            )
        except Exception:
            statuses.append(
                {"source": source.name, "status": "error", "results_count": source_count}
            )
    return {
        "jobs": [job.model_dump(mode="json") for job in found],
        "discarded_by_date": discarded,
        "sources": statuses,
    }
