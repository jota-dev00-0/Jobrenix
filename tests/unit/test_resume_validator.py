from domain.enums import EvidenceSourceType, ValidationStatus
from domain.models import (
    CandidateEvidence,
    CandidateProfile,
    Contact,
    Experience,
    ResumeContent,
    ResumeDraft,
)
from services.resume_validator import validate_resume_draft


def _profile() -> CandidateProfile:
    return CandidateProfile(
        id="p1",
        workspace_id="ws1",
        version=1,
        confirmed=True,
        contact=Contact(full_name="Jane Doe"),
        experiences=[Experience(company="Acme", role="Python Dev", achievements=["Built APIs"])],
        skills=["Python", "FastAPI"],
    )


def _evidence() -> list[CandidateEvidence]:
    return [
        CandidateEvidence(
            id="e1",
            workspace_id="ws1",
            profile_version=1,
            claim="Built APIs with Python at Acme",
            source_type=EvidenceSourceType.RESUME,
            source_ref="resume.pdf#exp1",
            verified=True,
        )
    ]


def _draft(**overrides) -> ResumeDraft:
    base = dict(
        id="d1",
        workspace_id="ws1",
        profile_version=1,
        job_id="j1",
        skill_name="career_resume_optimizer",
        skill_version_hash="h",
        content=ResumeContent(
            target_role="Backend",
            summary="Python dev",
            skills=["Python"],
            experiences=[
                Experience(company="Acme", role="Python Dev", achievements=["Built APIs"])
            ],
        ),
        evidence_refs=["e1"],
        gaps=[],
    )
    base.update(overrides)
    return ResumeDraft(**base)


def test_valid_draft_passes() -> None:
    report = validate_resume_draft(draft=_draft(), profile=_profile(), evidence=_evidence())
    assert report.ok is True
    assert report.status == ValidationStatus.VALID
    assert report.issues == []


def test_invented_skill_is_blocked() -> None:
    draft = _draft(
        content=ResumeContent(
            target_role="Backend",
            summary="x",
            skills=["Python", "Kubernetes"],
            experiences=[Experience(company="Acme", role="Python Dev")],
        )
    )
    report = validate_resume_draft(draft=draft, profile=_profile(), evidence=_evidence())
    assert report.ok is False
    assert report.status == ValidationStatus.INVALID
    assert any("Kubernetes" in i for i in report.issues)


def test_factual_conflict_company_role_is_blocked() -> None:
    draft = _draft(
        content=ResumeContent(
            target_role="Backend",
            summary="x",
            skills=["Python"],
            experiences=[Experience(company="OtherCo", role="CTO")],
        )
    )
    report = validate_resume_draft(draft=draft, profile=_profile(), evidence=_evidence())
    assert report.ok is False
    assert any("conflict" in i.lower() or "evidence" in i.lower() for i in report.issues)


def test_gap_without_evidence_stays_separate_not_skill() -> None:
    draft = _draft(
        content=ResumeContent(
            target_role="Backend", summary="x", skills=["Python"], experiences=[]
        ),
        gaps=["Kubernetes"],
        evidence_refs=["e1"],
    )
    report = validate_resume_draft(draft=draft, profile=_profile(), evidence=_evidence())
    assert report.ok is True
    assert "Kubernetes" in report.gaps
    assert "Kubernetes" not in report.approved_skills
