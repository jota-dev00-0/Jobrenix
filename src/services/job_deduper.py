from __future__ import annotations

from domain.models import Job


def _merge_sources(existing: Job, incoming: Job) -> Job:
    sources = list(existing.raw_metadata.get("sources", [existing.source]))
    for source in incoming.raw_metadata.get("sources", [incoming.source]):
        if source not in sources:
            sources.append(source)
    metadata = {**existing.raw_metadata, **incoming.raw_metadata, "sources": sources}
    # prefer non-null fields
    return existing.model_copy(
        update={
            "company": existing.company or incoming.company,
            "location": existing.location or incoming.location,
            "description": existing.description or incoming.description,
            "raw_metadata": metadata,
        }
    )


def dedupe_jobs(jobs: list[Job]) -> list[Job]:
    by_key: dict[str, Job] = {}
    order: list[str] = []
    for job in jobs:
        key = job.dedupe_key
        if key not in by_key:
            by_key[key] = job
            order.append(key)
        else:
            by_key[key] = _merge_sources(by_key[key], job)
    return [by_key[key] for key in order]
