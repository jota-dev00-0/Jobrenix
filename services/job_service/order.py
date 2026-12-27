from datetime import UTC, datetime

from .models import Job

MIN_DATE = datetime.min.replace(tzinfo=UTC)


def order_jobs(
    jobs: list[Job], *, mode: str, coverage: dict[str, float] | None = None
) -> list[Job]:
    if mode == "recent":
        return sorted(
            jobs,
            key=lambda job: (job.published_at or MIN_DATE, job.collected_at, job.id),
            reverse=True,
        )
    if mode == "collected":
        return sorted(jobs, key=lambda job: (job.collected_at, job.id), reverse=True)
    if mode == "relevance":
        scores = coverage or {}
        return sorted(
            jobs,
            key=lambda job: (
                scores.get(job.id, 0.0),
                job.published_at or MIN_DATE,
                job.collected_at,
                job.id,
            ),
            reverse=True,
        )
    raise ValueError("Ordenação inválida")
