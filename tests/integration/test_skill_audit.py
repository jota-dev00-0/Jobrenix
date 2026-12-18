import os
from datetime import UTC, datetime

from domain.enums import JobVerificationStatus
from domain.models import (
    CandidateProfile,
    Contact,
    Experience,
    Job,
)
from infra.db.migrations.init_db import init_db
from infra.db.session import get_sessionmaker
from infra.repositories.job_repo import JobRepository
from infra.repositories.profile_repo import ProfileRepository
from services.audit import audit_export_approval, audit_skill_execution


def _profile() -> CandidateProfile:
    return CandidateProfile(
        id="p-audit",
        workspace_id="ws-audit",
        version=1,
        confirmed=True,
        contact=Contact(full_name="Audit"),
        summary="Audit profile",
        experiences=[Experience(company="Acme", role="Auditor", achievements=["Checked things"])],
        skills=["audit"],
    )


def _job() -> Job:
    return Job(
        id="j-audit",
        workspace_id="ws-audit",
        source="tavily",
        source_url="https://example.com/job/audit",
        collected_at=datetime(2026, 1, 1, tzinfo=UTC),
        title="Audit Job",
        company="Acme",
        description="Job for audit testing",
        requirements=["audit"],
        status=JobVerificationStatus.ACTIVE,
        dedupe_key="dk-audit",
        raw_metadata={"sources": ["tavily"]},
    )


def test_skill_execution_audit_registred() -> None:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL required")
    init_db(url)
    Session = get_sessionmaker(url)
    with Session() as session:
        ProfileRepository(session).save_confirmed_profile(_profile())
        JobRepository(session).upsert(_job())
        session.commit()

    record = audit_skill_execution(
        skill_name="career_resume_optimizer",
        skill_version_hash="abc123",
        workspace_id="ws-audit",
        run_id="run-audit-1",
        status="completed",
        references={"profile_id": "p-audit", "job_id": "j-audit"},
    )

    assert record.id.startswith("skill_exec_")
    assert record.skill_name == "career_resume_optimizer"
    assert record.skill_version_hash == "abc123"
    assert record.status == "completed"
    assert record.workspace_id == "ws-audit"


def test_export_audit_registred() -> None:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL required")
    init_db(url)
    Session = get_sessionmaker(url)
    with Session() as session:
        ProfileRepository(session).save_confirmed_profile(_profile())
        JobRepository(session).upsert(_job())
        session.commit()

    record = audit_export_approval(
        draft_id="d1",
        workspace_id="ws-audit",
        approved=True,
        exported_formats=["md", "pdf", "docx"],
    )

    assert record.entity_type == "resume_draft"
    assert record.action == "export_approval"
    assert record.metadata_json["approved"] is True
    assert set(record.metadata_json["exported_formats"]) == {"md", "pdf", "docx"}
