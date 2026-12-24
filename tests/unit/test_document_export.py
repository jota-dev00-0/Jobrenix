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


def test_export_includes_full_contact(tmp_path):
    from docx import Document
    from pypdf import PdfReader

    from domain.models import CandidateProfile, Contact
    from services.exporters.service import export_approved_draft

    draft = _draft()
    draft.approved = True
    contact = Contact(
        full_name="Pessoa Exemplo",
        phone="00000",
        email="demo@example.org",
        linkedin="linkedin.example",
        github="github.example",
    )
    profile = CandidateProfile(id="x", workspace_id="ws", confirmed=True, contact=contact)
    artifacts = export_approved_draft(
        workspace_id="ws", draft=draft, profile=profile, base_dir=tmp_path
    )
    for a in artifacts:
        path = Path(a.path)
        if a.format == "md":
            text = path.read_text()
        elif a.format == "docx":
            text = " ".join(p.text for p in Document(path).paragraphs)
        else:
            text = " ".join(p.extract_text() for p in PdfReader(path).pages)
        for value in (
            "PESSOA EXEMPLO" if a.format == "pdf" else "Pessoa Exemplo",
            "00000",
            "demo@example.org",
            "linkedin.example",
            "github.example",
        ):
            assert value in " ".join(text.split())
