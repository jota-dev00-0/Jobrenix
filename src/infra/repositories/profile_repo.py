from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from domain.enums import EvidenceSourceType
from domain.models import CandidateEvidence, CandidateProfile
from infra.db.models import EvidenceRecord, ProfileRecord


class ProfileRepository:
    def __init__(self, session: Session):
        self.session = session

    def save_profile(
        self, profile: CandidateProfile, *, confirmed: bool = False
    ) -> CandidateProfile:
        existing = self.session.scalar(
            select(ProfileRecord)
            .where(
                ProfileRecord.workspace_id == profile.workspace_id,
                ProfileRecord.profile_id == profile.id,
            )
            .order_by(ProfileRecord.version.desc())
        )
        next_version = 1 if existing is None else existing.version + 1
        payload = profile.model_copy(
            update={"version": next_version, "confirmed": confirmed}
        ).model_dump(mode="json")
        record = ProfileRecord(
            workspace_id=profile.workspace_id,
            profile_id=profile.id,
            version=next_version,
            confirmed=confirmed,
            payload_json=payload,
        )
        self.session.add(record)
        self.session.flush()
        return CandidateProfile.model_validate(payload)

    def save_confirmed_profile(self, profile: CandidateProfile) -> CandidateProfile:
        saved = self.save_profile(profile, confirmed=True)
        self.session.commit()
        return saved

    def confirm_profile(self, *, workspace_id: str, profile_id: str) -> CandidateProfile | None:
        latest = self.get_latest(workspace_id=workspace_id, profile_id=profile_id)
        if latest is None:
            return None
        if latest.confirmed:
            return latest
        saved = self.save_profile(latest, confirmed=True)
        self.session.commit()
        return saved

    def get_latest(self, *, workspace_id: str, profile_id: str) -> CandidateProfile | None:
        record = self.session.scalar(
            select(ProfileRecord)
            .where(
                ProfileRecord.workspace_id == workspace_id,
                ProfileRecord.profile_id == profile_id,
            )
            .order_by(ProfileRecord.version.desc())
        )
        return CandidateProfile.model_validate(record.payload_json) if record else None

    def list_versions(self, *, workspace_id: str, profile_id: str) -> list[CandidateProfile]:
        rows = self.session.scalars(
            select(ProfileRecord)
            .where(
                ProfileRecord.workspace_id == workspace_id,
                ProfileRecord.profile_id == profile_id,
            )
            .order_by(ProfileRecord.version.asc())
        ).all()
        return [CandidateProfile.model_validate(r.payload_json) for r in rows]

    def save_evidence(self, evidence: CandidateEvidence) -> CandidateEvidence:
        record = EvidenceRecord(**evidence.model_dump())
        self.session.add(record)
        self.session.commit()
        return evidence

    def list_evidence(self, *, workspace_id: str, profile_version: int) -> list[CandidateEvidence]:
        rows = self.session.scalars(
            select(EvidenceRecord)
            .where(
                EvidenceRecord.workspace_id == workspace_id,
                EvidenceRecord.profile_version == profile_version,
            )
            .order_by(EvidenceRecord.created_at.asc())
        ).all()
        return [
            CandidateEvidence(
                id=r.id,
                workspace_id=r.workspace_id,
                profile_version=r.profile_version,
                claim=r.claim,
                source_type=EvidenceSourceType(r.source_type),
                source_ref=r.source_ref,
                verified=r.verified,
            )
            for r in rows
        ]
