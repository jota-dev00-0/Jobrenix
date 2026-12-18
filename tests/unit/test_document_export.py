from pathlib import Path

from domain.models import Experience, ResumeContent, ResumeDraft
from services.document_export import export_document


def _draft() -> ResumeDraft:
    return ResumeDraft(
        id="d1",
        workspace_id="ws",
        profile_version=1,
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
    )


def test_export_creates_md_pdf_docx(tmp_path: Path) -> None:
    for fmt in ["md", "pdf", "docx"]:
        art = export_document(workspace_id="ws1", draft=_draft(), fmt=fmt, base_dir=tmp_path)
        p = Path(art.path)
        assert p.exists()
        assert p.suffix == f".{fmt}"
        assert p.stat().st_size > 0
        assert art.sha256
        assert art.format == fmt
