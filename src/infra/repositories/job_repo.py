from __future__ import annotations

from typing import Literal, cast

from pydantic import HttpUrl
from sqlalchemy import select
from sqlalchemy.orm import Session

from domain.enums import JobVerificationStatus
from domain.models import Job
from infra.db.models import JobRecord
from services.job_deduper import provenance
from services.job_origin import parse_date


class JobRepository:
    def __init__(self, session: Session):
        self.session = session

    def upsert(self, job: Job) -> Job:
        identity = JobRecord.dedupe_key == job.dedupe_key
        key = job.raw_metadata.get("content_dedupe_key")
        if key:
            identity = identity | (
                JobRecord.raw_metadata_json["content_dedupe_key"].as_string() == key
            )
        existing = self.session.scalar(
            select(JobRecord).where(JobRecord.workspace_id == job.workspace_id, identity)
        )
        date = job.published_at or parse_date(job.raw_metadata.get("posted_at"))
        precision = job.date_precision or ("exact" if date else None)
        if existing:
            previous = self._to_model(existing)
            merged = {**previous.raw_metadata, **job.raw_metadata, **provenance(previous, job)}
            if date and (not existing.published_at or precision == "exact"):
                existing.published_at = date
                existing.date_precision = precision
            elif existing.published_at:
                merged["posted_at"] = existing.published_at.isoformat()
            existing.publisher = existing.publisher or job.publisher
            existing.apply_url = existing.apply_url or job.apply_url
            existing.raw_metadata_json = merged
            existing.company = existing.company or job.company
            existing.location = existing.location or job.location
            if job.description and existing.description != job.description:
                existing.description = job.description
                existing.analysis_json = None
                existing.requirements_json = job.requirements
            if job.analysis_json and existing.description == job.description:
                existing.analysis_json = job.analysis_json
                existing.requirements_json = job.requirements
            elif not existing.analysis_json and job.requirements:
                existing.requirements_json = job.requirements
            self.session.commit()
            return self._to_model(existing)

        record = JobRecord(
            id=job.id,
            workspace_id=job.workspace_id,
            source=job.source,
            source_url=str(job.source_url),
            collected_at=job.collected_at,
            title=job.title,
            company=job.company,
            location=job.location,
            description=job.description,
            analysis_json=job.analysis_json,
            requirements_json=job.requirements,
            status=job.status.value,
            dedupe_key=job.dedupe_key,
            raw_metadata_json={**job.raw_metadata, **provenance(job)},
            published_at=date,
            date_precision=precision,
            publisher=job.publisher,
            apply_url=job.apply_url,
        )
        self.session.add(record)
        self.session.commit()
        return self._to_model(record)

    def list_jobs(self, *, workspace_id: str, status: str | None = None) -> list[Job]:
        stmt = select(JobRecord).where(JobRecord.workspace_id == workspace_id)
        if status:
            stmt = stmt.where(JobRecord.status == status)
        stmt = stmt.order_by(JobRecord.collected_at.desc())
        rows = self.session.scalars(stmt).all()
        return [self._to_model(r) for r in rows]

    def get(self, *, job_id: str, workspace_id: str) -> Job | None:
        stmt = select(JobRecord).where(
            JobRecord.id == job_id, JobRecord.workspace_id == workspace_id
        )
        record = self.session.scalar(stmt)
        return self._to_model(record) if record else None

    @staticmethod
    def _to_model(record: JobRecord) -> Job:
        return Job(
            id=record.id,
            published_at=record.published_at,
            date_precision=cast(
                Literal["updated", "exact", "approximate"] | None, record.date_precision
            ),
            publisher=record.publisher,
            apply_url=record.apply_url,
            workspace_id=record.workspace_id,
            source=record.source,
            source_url=HttpUrl(record.source_url),
            collected_at=record.collected_at,
            title=record.title,
            company=record.company,
            location=record.location,
            description=record.description,
            analysis_json=record.analysis_json,
            requirements=record.requirements_json or [],
            status=JobVerificationStatus(record.status),
            dedupe_key=record.dedupe_key,
            raw_metadata=record.raw_metadata_json or {},
        )
