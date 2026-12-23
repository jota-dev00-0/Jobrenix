from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from domain.enums import ApplicationStatus, EvidenceSourceType, JobVerificationStatus
from domain.models import ApplicationRecord, CandidateEvidence, CandidateProfile, Job


def test_profile_schema_accepts_minimal_valid_profile() -> None:
    profile = CandidateProfile(id="p1", workspace_id="w1")
    assert profile.confirmed is False
    assert profile.skills == []


def test_evidence_requires_origin() -> None:
    with pytest.raises(ValidationError):
        CandidateEvidence(
            id="e1",
            workspace_id="w1",
            profile_version=1,
            claim="Knows Python",
            source_type=EvidenceSourceType.RESUME,
            source_ref="",
            verified=True,
        )


def test_job_rejects_invalid_status() -> None:
    with pytest.raises(ValidationError):
        Job(
            id="j1",
            workspace_id="w1",
            source="tavily",
            source_url="https://example.com/job",
            collected_at=datetime.now(UTC),
            title="Dev",
            status="maybe",  # type: ignore[arg-type]
            dedupe_key="k1",
        )


def test_application_status_enum() -> None:
    record = ApplicationRecord(
        id="a1",
        workspace_id="w1",
        job_id="j1",
        status=ApplicationStatus.SAVED,
    )
    assert record.status == ApplicationStatus.SAVED
    assert JobVerificationStatus.UNVERIFIED.value == "unverified"


def test_resume_contact_roundtrip() -> None:
    from domain.models import Contact, ResumeContent

    assert Contact().github is None
    assert ResumeContent().soft_skills == []
    contact = Contact(github="https://github.com/example", full_name="Example",
                      phone="000", email="test@example.invalid", linkedin="example")
    content = ResumeContent(**contact.model_dump(exclude={"location"}), soft_skills=["Listening"])
    assert ResumeContent.model_validate_json(content.model_dump_json()) == content
