from __future__ import annotations

import hashlib
from datetime import UTC, datetime

from domain.enums import JobVerificationStatus
from domain.models import Job
from infra.sources.base import JobSourceResult


def build_dedupe_key(*, title: str, company: str | None, source_url: str) -> str:
    base = "|".join(
        [
            (company or "").strip().lower(),
            title.strip().lower(),
            source_url.strip().lower(),
        ]
    )
    return hashlib.sha256(base.encode("utf-8")).hexdigest()[:24]


def normalize_job(
    result: JobSourceResult,
    *,
    workspace_id: str,
    job_id: str,
    collected_at: datetime | None = None,
) -> Job:
    collected = collected_at or datetime.now(UTC)
    return Job(
        id=job_id,
        workspace_id=workspace_id,
        source=result.source,
        source_url=result.source_url,
        collected_at=collected,
        title=result.title.strip(),
        company=result.company.strip() if result.company else None,
        location=result.location.strip() if result.location else None,
        description=result.description,
        status=JobVerificationStatus.UNVERIFIED,
        dedupe_key=build_dedupe_key(
            title=result.title,
            company=result.company,
            source_url=str(result.source_url),
        ),
        raw_metadata={
            **result.raw_metadata,
            "sources": [result.source],
            "posted_at": result.posted_at,
        },
    )
