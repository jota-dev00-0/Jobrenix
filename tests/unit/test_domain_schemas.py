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
    contact = Contact(
        github="https://github.com/example",
        full_name="Example",
        phone="000",
        email="test@example.invalid",
        linkedin="example",
    )
    content = ResumeContent(**contact.model_dump(exclude={"location"}), soft_skills=["Listening"])
    assert ResumeContent.model_validate_json(content.model_dump_json()) == content
    assert (
        content.full_name,
        content.email,
        content.phone,
        content.linkedin,
        content.github,
        content.soft_skills,
    ) == (
        "Example",
        "test@example.invalid",
        "000",
        "example",
        "https://github.com/example",
        ["Listening"],
    )


def test_job_origin_and_analysis() -> None:
    from services.job_analyzer import JobAnalysis

    now = datetime.now(UTC)
    job = Job.model_validate(
        dict(
            id="j",
            workspace_id="w",
            source="feed",
            source_url="https://example.invalid",
            collected_at=now,
            title="Dev",
            company="Employer",
            dedupe_key="key",
        )
    )
    assert job.published_at is job.apply_url is job.publisher is job.date_precision is None
    enriched = Job(
        **{
            **job.model_dump(),
            "publisher": "board",
            "published_at": now,
            "date_precision": "exact",
            "apply_url": "https://example.invalid/apply",
        }
    )
    assert (enriched.company, enriched.publisher, enriched.source) == ("Employer", "board", "feed")
    assert enriched.published_at == now
    assert enriched.date_precision == "exact"
    assert str(enriched.apply_url) == "https://example.invalid/apply"
    analysis = JobAnalysis(role="Dev")
    assert analysis.available and analysis.evidence == {}
    assert JobAnalysis(role="Dev", evidence={"Dev": ["Dev"]}).evidence["Dev"] == ["Dev"]
