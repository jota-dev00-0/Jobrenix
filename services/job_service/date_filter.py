from datetime import UTC, datetime, timedelta

from .models import Job

ALLOWED_DAYS = {1, 3, 7, 14, 30}


def filter_publication(
    jobs: list[Job],
    *,
    days: int | None,
    hide_unknown: bool = False,
    now: datetime | None = None,
) -> tuple[list[Job], int]:
    if days is not None and days not in ALLOWED_DAYS:
        raise ValueError("Período inválido")
    current = now or datetime.now(UTC)
    cutoff = current - timedelta(days=days) if days is not None else None
    kept = []
    for job in jobs:
        date = job.published_at
        if date is None:
            if not hide_unknown:
                kept.append(job)
        elif cutoff is None or date.astimezone(UTC) >= cutoff:
            kept.append(job)
    return kept, len(jobs) - len(kept)
