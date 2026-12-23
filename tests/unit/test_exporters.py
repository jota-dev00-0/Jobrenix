from pathlib import Path

import pytest

from domain.models import Experience, ResumeContent, ResumeDraft
from services.exporters.service import export_approved_draft


def _draft(*, approved: bool = True) -> ResumeDraft:
    return ResumeDraft(
        id="d-exp-1",
        workspace_id="ws1",
        profile_version=2,
        job_id="j1",
        skill_name="career_resume_optimizer",
        skill_version_hash="abc",
        content=ResumeContent(
            target_role="Backend Python",
            summary="Built APIs.",
            skills=["Python"],
            experiences=[Experience(company="Acme", role="Dev", achievements=["Built API"])],
        ),
        gaps=["Kubernetes"],
        approved=approved,
    )


def test_export_approved_draft_creates_three_formats_same_version(tmp_path: Path) -> None:
    artifacts = export_approved_draft(workspace_id="ws1", draft=_draft(), base_dir=tmp_path)
    assert {a.format for a in artifacts} == {"md", "pdf", "docx"}
    assert {a.draft_id for a in artifacts} == {"d-exp-1"}
    assert all(Path(a.path).exists() for a in artifacts)
    names = {Path(a.path).stem for a in artifacts}
    assert len(names) == 1  # same base name/versioned content target


def test_export_requires_approval(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        export_approved_draft(workspace_id="ws1", draft=_draft(approved=False), base_dir=tmp_path)


def test_export_blocks_path_outside_workspace(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="escapes base directory"):
        export_approved_draft(workspace_id="../evil", draft=_draft(), base_dir=tmp_path)


def test_resume_view_model_approved_content() -> None:
    from domain.models import CandidateProfile, Contact, Education, Project
    from services.exporters.templates.model import build_resume_view_model

    draft = _draft()
    draft.content.keywords = ["internal"]
    draft.content.github = "stale"
    draft.content.projects = [Project(name="Demo", evidence_ref="https://github.com/example/demo")]
    draft.content.education = [Education(institution="School")]
    draft.content.certifications = ["Course"]
    draft.content.soft_skills = ["Listening"]
    draft.content.languages = ["Português"]
    profile = CandidateProfile(
        id="p",
        workspace_id="ws1",
        version=2,
        confirmed=True,
        contact=Contact(
            full_name="Example",
            phone="000",
            email="test@example.invalid",
            github="https://github.com/example",
            linkedin="example",
        ),
    )
    view = build_resume_view_model(draft, profile)
    assert view.github == profile.contact.github
    assert view.full_name == "Example" and view.phone == "000"
    assert view.email == profile.contact.email and view.linkedin == "example"
    assert view.github_links == {"Demo": draft.content.projects[0].evidence_ref}
    assert view.courses == ["Course"] and view.education == draft.content.education
    assert view.languages == ["Português"] and view.soft_skills == ["Listening"]
    assert view.skills == ["Python"] and view.experiences == draft.content.experiences
    assert not hasattr(view, "keywords") and not hasattr(view, "gaps")


def test_minimal_resume_view_model() -> None:
    from domain.models import CandidateProfile, Contact
    from services.exporters.templates.model import build_resume_view_model

    draft = _draft()
    draft.content = ResumeContent()
    profile = CandidateProfile(id="p", workspace_id="ws1", version=2, contact=Contact(phone="000"))
    for source in (None, profile):
        view = build_resume_view_model(draft, source)
        assert view.phone is view.github is view.full_name is None
        assert not view.projects and not view.courses and not view.objective_levels


def test_view_model_limits_levels_and_contact_to_draft_version() -> None:
    from domain.models import CandidateProfile
    from services.exporters.templates.model import build_resume_view_model

    draft = _draft()
    draft.content.target_role = "Dev Júnior"
    assert build_resume_view_model(draft).objective_levels == ["JÚNIOR"]
    with pytest.raises(ValueError, match="version"):
        build_resume_view_model(draft, CandidateProfile(id="p", workspace_id="ws1", confirmed=True))
