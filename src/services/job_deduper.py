from __future__ import annotations

from domain.models import Job

_SOURCE_PRIORITY = {"serpapi": 3, "radar_empregos": 2, "jooble": 1, "tavily": 0}


def _best(existing: Job, incoming: Job) -> tuple[Job, Job]:
    """Return (primary, secondary) preferring richer description then source priority."""
    e_score = len(existing.description or "")
    i_score = len(incoming.description or "")
    if i_score > e_score:
        return incoming, existing
    if i_score < e_score:
        return existing, incoming
    e_pri = _SOURCE_PRIORITY.get(existing.source, 0)
    i_pri = _SOURCE_PRIORITY.get(incoming.source, 0)
    if i_pri > e_pri:
        return incoming, existing
    return existing, incoming  # stable: keep first-seen on tie


def provenance(*jobs: Job) -> dict[str, list[str]]:
    history: dict[str, list[str]] = {"links": [], "publishers": [], "sources": []}
    for job in jobs:
        meta = job.raw_metadata
        options = [o for o in meta.get("apply_options") or [] if isinstance(o, dict)]
        values: dict[str, list[object]] = {
            "links": [
                str(job.source_url),
                job.apply_url,
                meta.get("share_link"),
                *(o.get("link") for o in options),
            ],
            "publishers": [job.publisher, *(o.get("title") for o in options)],
            "sources": [job.source],
        }
        for key, items in values.items():
            for item in [*meta.get(key, []), *items]:
                if isinstance(item, str) and item and item not in history[key]:
                    history[key].append(item)
    return history


def _merge_sources(primary: Job, secondary: Job, *, source_order: list[str]) -> Job:
    metadata = {
        **secondary.raw_metadata,
        **primary.raw_metadata,
        **provenance(primary, secondary),
        "sources": source_order,
    }
    # Preserve origin URL/dedupe_key of primary; fill missing fields from secondary.
    return primary.model_copy(
        update={
            "published_at": primary.published_at or secondary.published_at,
            "date_precision": primary.date_precision
            if primary.published_at
            else secondary.date_precision,
            "company": primary.company or secondary.company,
            "location": primary.location or secondary.location,
            "description": primary.description or secondary.description,
            "raw_metadata": metadata,
        }
    )


def _merge(existing: Job, incoming: Job) -> Job:
    primary, secondary = _best(existing, incoming)
    # Stable provenance order: first-seen source names.
    source_order: list[str] = []
    for job in (existing, incoming):
        for source in job.raw_metadata.get("sources", [job.source]):
            if source not in source_order:
                source_order.append(source)
    return _merge_sources(primary, secondary, source_order=source_order)


def dedupe_jobs(jobs: list[Job]) -> list[Job]:
    by_key: dict[str, Job] = {}
    key_to_canonical: dict[str, str] = {}
    order: list[str] = []
    for job in jobs:
        keys = [job.dedupe_key]
        content_key = job.raw_metadata.get("content_dedupe_key")
        if isinstance(content_key, str) and content_key:
            keys.append(content_key)

        canonical = next((key_to_canonical[k] for k in keys if k in key_to_canonical), None)
        if canonical is None:
            canonical = job.dedupe_key
            by_key[canonical] = job
            order.append(canonical)
        else:
            by_key[canonical] = _merge(by_key[canonical], job)

        for key in keys:
            key_to_canonical[key] = canonical
        # also index the canonical key in case it wasn't in keys
        key_to_canonical[canonical] = canonical
    return [by_key[key] for key in order]
