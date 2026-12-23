from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import UTC, datetime

from domain.enums import JobVerificationStatus
from domain.models import Job
from infra.sources.base import JobSourceResult
from services.job_origin import extract_job_origin, extract_requirements


def _norm_text(value: str | None) -> str:
    if not value:
        return ""
    normalized = unicodedata.normalize("NFKD", value)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    lowered = ascii_text.lower()
    cleaned = re.sub(r"[^a-z0-9\s]", " ", lowered)
    return re.sub(r"\s+", " ", cleaned).strip()


def build_dedupe_key(*, title: str, company: str | None, source_url: str) -> str:
    base = "|".join(
        [
            _norm_text(company),
            _norm_text(title),
            source_url.strip().lower(),
        ]
    )
    return hashlib.sha256(base.encode("utf-8")).hexdigest()[:24]


def build_content_dedupe_key(
    *,
    title: str,
    company: str | None,
    location: str | None,
    description: str | None,
) -> str | None:
    title_n = _norm_text(title)
    company_n = _norm_text(company)
    location_n = _norm_text(location)
    desc_n = _norm_text(description)
    # Cross-source identity key: same company+title+location means same posting.
    if company_n and title_n:
        base = "|".join([company_n, title_n, location_n])
        return "content:" + hashlib.sha256(base.encode("utf-8")).hexdigest()[:24]
    # Fallback for missing company: require meaningful description.
    if title_n and len(desc_n) >= 40:
        base = "|".join([title_n, location_n, desc_n[:300]])
        return "content:" + hashlib.sha256(base.encode("utf-8")).hexdigest()[:24]
    return None


def normalize_job(
    result: JobSourceResult,
    *,
    workspace_id: str,
    job_id: str,
    collected_at: datetime | None = None,
) -> Job:
    collected = collected_at or datetime.now(UTC)
    description = result.description.strip() if isinstance(result.description, str) else None
    content_key = build_content_dedupe_key(
        title=result.title,
        company=result.company,
        location=result.location,
        description=description,
    )
    origin = extract_job_origin(result, collected_at=collected)
    return Job(
        publisher=origin.publisher,
        published_at=origin.published_at,
        date_precision=origin.date_precision,
        apply_url=origin.apply_url,
        id=job_id,
        workspace_id=workspace_id,
        source=result.source,
        source_url=result.source_url,
        collected_at=collected,
        title=result.title.strip(),
        company=(result.company or "").strip() or None,
        location=result.location.strip() if result.location else None,
        description=description,
        requirements=extract_requirements(description),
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
            "content_dedupe_key": content_key,
        },
    )
