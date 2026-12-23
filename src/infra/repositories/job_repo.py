from __future__ import annotations

from pydantic import HttpUrl
from sqlalchemy import select
from sqlalchemy.orm import Session

from domain.enums import JobVerificationStatus
from domain.models import Job
from infra.db.models import JobRecord


class JobRepository:
    def __init__(self, session: Session):
        self.session = session

    def upsert(self, job: Job) -> Job:
        existing = self.session.scalar(
            select(JobRecord).where(
                JobRecord.workspace_id == job.workspace_id,
                JobRecord.dedupe_key == job.dedupe_key,
            )
        )
        if existing:
            sources = list(existing.raw_metadata_json.get("sources", [existing.source]))
            for source in job.raw_metadata.get("sources", [job.source]):
                if source not in sources:
                    sources.append(source)
            merged = {**existing.raw_metadata_json, **job.raw_metadata, "sources": sources}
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
            raw_metadata_json=job.raw_metadata,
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
