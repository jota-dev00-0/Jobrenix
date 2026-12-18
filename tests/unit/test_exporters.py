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
