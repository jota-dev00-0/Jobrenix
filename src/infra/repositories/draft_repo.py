from __future__ import annotations

from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from domain.enums import ValidationStatus
from domain.models import ExportedDocument, ResumeContent, ResumeDraft
from infra.db.models import ApplicationRecordDB, DraftRecord, ExportRecord


class DraftRepository:
    def __init__(self, session: Session):
        self.session = session

    def save(
        self, draft: ResumeDraft, *, validation_issues: list[str] | None = None
    ) -> ResumeDraft:
        record = self.session.get(DraftRecord, draft.id)
        payload = draft.model_dump(mode="json")
        if record is None:
            record = DraftRecord(
                id=draft.id,
                workspace_id=draft.workspace_id,
                profile_id=payload.get("profile_id", ""),
                profile_version=draft.profile_version,
                job_id=draft.job_id,
                skill_name=draft.skill_name,
                skill_version_hash=draft.skill_version_hash,
                content_json=payload["content"],
                evidence_refs_json=draft.evidence_refs,
                gaps_json=draft.gaps,
                validation_status=draft.validation_status.value,
                validation_issues_json=validation_issues or [],
                approved=draft.approved,
            )
            self.session.add(record)
        else:
            record.profile_version = draft.profile_version
            record.job_id = draft.job_id
            record.skill_name = draft.skill_name
            record.skill_version_hash = draft.skill_version_hash
            record.content_json = payload["content"]
            record.evidence_refs_json = draft.evidence_refs
            record.gaps_json = draft.gaps
            record.validation_status = draft.validation_status.value
            record.validation_issues_json = validation_issues or []
            record.approved = draft.approved
        self.session.commit()
        self.session.refresh(record)
        return self._to_model(record)

    def get(self, *, draft_id: str, workspace_id: str | None = None) -> ResumeDraft | None:
        record = self.session.get(DraftRecord, draft_id)
        if record is None:
            return None
        if workspace_id and record.workspace_id != workspace_id:
            return None
        return self._to_model(record)

    def get_record(self, *, draft_id: str, workspace_id: str | None = None) -> DraftRecord | None:
        record = self.session.get(DraftRecord, draft_id)
        if record is None:
            return None
        if workspace_id and record.workspace_id != workspace_id:
            return None
        return record

    def list_by_workspace(self, *, workspace_id: str) -> list[ResumeDraft]:
        rows = self.session.scalars(
            select(DraftRecord)
            .where(DraftRecord.workspace_id == workspace_id)
            .order_by(DraftRecord.created_at.desc())
        ).all()
        return [self._to_model(r) for r in rows]

    def save_exports(self, artifacts: list[ExportedDocument]) -> list[ExportedDocument]:
        for artifact in artifacts:
            record = ExportRecord(
                id=artifact.id or str(uuid4()),
                workspace_id=artifact.workspace_id,
                draft_id=artifact.draft_id,
                format=artifact.format,
                path=artifact.path,
                sha256=artifact.sha256,
                created_at=artifact.created_at,
            )
            self.session.add(record)
        self.session.commit()
        return artifacts

    def list_exports(self, *, draft_id: str, workspace_id: str) -> list[ExportedDocument]:
        rows = self.session.scalars(
            select(ExportRecord)
            .where(ExportRecord.workspace_id == workspace_id, ExportRecord.draft_id == draft_id)
            .order_by(ExportRecord.created_at.asc())
        ).all()
        return [
            ExportedDocument(
                id=r.id,
                workspace_id=r.workspace_id,
                draft_id=r.draft_id,
                format=r.format,  # type: ignore[arg-type]
                path=r.path,
                sha256=r.sha256,
                created_at=r.created_at,
            )
            for r in rows
        ]

    def save_application(
        self,
        *,
        workspace_id: str,
        job_id: str,
        draft_id: str,
        status: str = "applied",
        notes: str | None = None,
    ) -> ApplicationRecordDB:
        record = ApplicationRecordDB(
            id=str(uuid4()),
            workspace_id=workspace_id,
            job_id=job_id,
            draft_id=draft_id,
            status=status,
            notes=notes,
        )
        self.session.add(record)
        self.session.commit()
        self.session.refresh(record)
        return record

    @staticmethod
    def _to_model(record: DraftRecord) -> ResumeDraft:
        return ResumeDraft(
            id=record.id,
            workspace_id=record.workspace_id,
            profile_version=record.profile_version,
            job_id=record.job_id,
            skill_name=record.skill_name,
            skill_version_hash=record.skill_version_hash,
            content=ResumeContent.model_validate(record.content_json or {}),
            evidence_refs=list(record.evidence_refs_json or []),
            gaps=list(record.gaps_json or []),
            validation_status=ValidationStatus(record.validation_status),
            approved=record.approved,
        )
