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
    for artifact in artifacts:
        text = read_artifact(artifact)
        assert "Built APIs." in text and ("ACME" if artifact.format == "pdf" else "Acme") in text
    second = _draft()
    second.id, second.profile_version = "next", 3
    second.content.summary = "Segunda revisão"
    for artifact in export_approved_draft(workspace_id="ws1", draft=second, base_dir=tmp_path):
        text = read_artifact(artifact)
        assert (
            artifact.draft_id == "next" and "Segunda revisão" in text and "Built APIs." not in text
        )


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


def sample(count=3):
    from domain.models import Education, Project

    draft = _draft()
    c = draft.content
    c.full_name = "Pessoa Exemplo"
    c.target_role = "Backend Júnior"
    c.summary = "Desenvolvimento de APIs em Python – integração com sistemas em Łódź e Ω Ж."
    c.phone, c.email, c.linkedin, c.github = (
        "00000",
        "dev@example.org",
        "linkedin.example",
        "github.example",
    )
    c.skills += ["SQL", "Git"]
    c.soft_skills = ["Comunicação", "Organização"]
    c.languages = ["Português", "Inglês"]
    c.education = [
        Education(
            institution="Instituto Virtual", degree="Computação", start_date="2023", end_date="2026"
        )
    ]
    c.certifications = ["Cloud Básico"]
    c.projects = [
        Project(
            name=f"Projeto{i}",
            description="API de consulta e processamento de dados em tempo real.",
            technologies=["FastAPI"],
            evidence_ref=f"https://github.com/example/api{i}",
        )
        for i in range(count)
    ]
    return draft


def make_doc(path, count):
    from docx import Document

    from services.exporters.templates.docx_template import render_docx
    from services.exporters.templates.model import build_resume_view_model

    render_docx(build_resume_view_model(sample(count)), path)
    return Document(path)


def test_docx_matches_anexo1_layout(tmp_path):
    doc = make_doc(tmp_path / "a.docx", 3)
    name = doc.paragraphs[0]
    assert name.alignment == 1 and name.runs[0].bold and name.runs[0].underline
    assert any(r.bold and "JÚNIOR" in r.text for p in doc.paragraphs for r in p.runs)
    assert any(r.italic and "2023" in r.text for p in doc.paragraphs for r in p.runs)
    assert any(p.style.name == "List Bullet" and "Comunicação" in p.text for p in doc.paragraphs)
    assert any(p.alignment == 1 and "Desenvolvimento" in p.text for p in doc.paragraphs)
    assert any(p.runs[0].bold and p.text == "Habilidades:" for p in doc.paragraphs if p.runs)
    body = "\n".join(p.text for p in doc.paragraphs)
    for item in (
        "Objetivo",
        "Formação",
        "Cursos",
        "Projetos",
        "github.com/example/api2",
        "Python | SQL",
        "Português | Inglês",
        "Habilidades Interpessoais",
        "Comunicação",
    ):
        assert item in body


def pages(path):
    import subprocess

    from pypdf import PdfReader

    subprocess.run(
        [
            "libreoffice",
            f"-env:UserInstallation={(path.parent / 'lo').as_uri()}",
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            str(path.parent),
            str(path),
        ],
        check=True,
        capture_output=True,
        timeout=40,
    )
    return PdfReader(path.with_suffix(".pdf")).pages


def test_docx_a4_two_pages_max(tmp_path):
    path = tmp_path / "a.docx"
    doc = make_doc(path, 6)
    s = doc.sections[0]
    assert [
        round(v.cm, 1)
        for v in (
            s.page_width,
            s.page_height,
            s.top_margin,
            s.bottom_margin,
            s.left_margin,
            s.right_margin,
        )
    ] == [21, 29.7, 2, 2, 2, 2]
    font = doc.styles["Normal"].font
    assert font.name == "Arial" and font.size.pt == 11 and not doc.tables
    assert not s._sectPr.xpath('./w:cols[@w:num != "1"]')
    assert len(pages(path)) <= 2


def test_docx_project_counts_0_3_6(tmp_path):
    for count in (0, 3, 6):
        path = tmp_path / f"{count}.docx"
        make_doc(path, count)
        result = pages(path)
        assert len(result) <= 2
        body = "".join(p.extract_text() for p in result)
        assert ("Projetos" in body) == bool(count)
        assert all(f"Projeto{i}" in body for i in range(count))
        assert body.count("processamento de dados") == count
        assert all(f"github.com/example/api{i}" in body for i in range(count))
        assert "Organização" in body


def make_pdf(path, count=3, experience=True):
    from pypdf import PdfReader

    from services.exporters.templates.model import build_resume_view_model
    from services.exporters.templates.pdf_template import render_pdf

    draft = sample(count)
    if not experience:
        draft.content.experiences = []
    render_pdf(build_resume_view_model(draft), path)
    result = PdfReader(path).pages
    return result, "".join(p.extract_text() for p in result)


def test_pdf_unicode_no_question_marks(tmp_path):
    _, body = make_pdf(tmp_path / "a.pdf")
    assert (
        "Łódź" in body and "Ж" in body and "Ω" in body and "ACME – DEV" in body and "?" not in body
    )
    draft = sample()
    draft.content.summary = "東京"
    exports = export_approved_draft(workspace_id="ws1", draft=draft, base_dir=tmp_path)
    assert "東京" in read_artifact(next(a for a in exports if a.format == "pdf"))


def test_pdf_matches_anexo2_layout(tmp_path):
    result, body = make_pdf(tmp_path / "a.pdf")
    for title in (
        "CONTATO",
        "PERFIL",
        "FORMAÇÃO",
        "COMPETÊNCIAS",
        "IDIOMAS",
        "EXPERIÊNCIA",
        "PROJETOS",
    ):
        assert title in body
    data = result[0].get_contents().get_data()
    assert data.count(b" l S") >= 3 and b" re f" in data and "HOBBIES" not in body
    assert b"0.9843 0.9725 0.9529 rg" in data and b"36.00 " in data
    assert "TELEFONE" in body and "E-MAIL" in body and "PESSOA EXEMPLO" in " ".join(body.split())
    positions = {}

    def locate(text, cm, tm, font, size):
        if text.strip() in ("FORMAÇÃO", "COMPETÊNCIAS", "IDIOMAS"):
            positions[text.strip()] = tm[4:6]

    result[0].extract_text(visitor_text=locate)
    x, y = zip(*(positions[k] for k in ("FORMAÇÃO", "COMPETÊNCIAS", "IDIOMAS")), strict=True)
    assert 35 < x[0] < 43 and x[1] - x[0] > 150 and x[2] - x[1] > 150
    assert max(y) - min(y) < 1


def test_pdf_projects_instead_of_experience(tmp_path):
    _, body = make_pdf(tmp_path / "a.pdf", 3, False)
    assert "PROJETOS" in body and "EXPERIÊNCIA" not in body


def test_pdf_font_a4_two_pages_max(tmp_path):
    result, _ = make_pdf(tmp_path / "a.pdf")
    assert len(result) == 1
    assert [round(float(v)) for v in result[0].mediabox[2:]] == [595, 842]
    fonts = result[0]["/Resources"]["/Font"]
    assert any("LibreFranklin" in str(f.get_object()["/BaseFont"]) for f in fonts.values())


def test_pdf_project_counts_0_3_6(tmp_path):
    for experience in (True, False):
        for count in (0, 3, 6):
            result, body = make_pdf(tmp_path / "a.pdf", count, experience)
            assert len(result) <= 2 and ("EXPERIÊNCIA" in body) == experience
            assert body.count("Projeto") == count
            assert " ".join(body.split()).count("tempo real.") == count
            for i in range(count):
                assert f"Projeto{i}" in body and f"github.com/example/api{i}" in body


def test_markdown_complete_without_review(tmp_path):
    from services.exporters.md_exporter import export_md

    draft = sample()
    draft.content.keywords = ["internal"]
    text = export_md(draft, tmp_path / "a.md").read_text()
    for value in (
        "Pessoa Exemplo",
        "00000",
        "dev@example.org",
        "linkedin.example",
        "github.example",
        "Projeto2",
        "Instituto Virtual",
        "Cloud Básico",
        "Português",
        "Organização",
    ):
        assert value in text
    assert not any(v in text for v in ("Gaps", "Keywords", "internal", "Kubernetes"))


def test_docx_exporter_uses_template(tmp_path):
    from docx import Document

    from services.exporters.docx_exporter import export_docx

    doc = Document(export_docx(sample(), tmp_path / "a.docx"))
    assert doc.paragraphs[0].text == "Pessoa Exemplo"
    assert doc.paragraphs[0].runs[0].underline
    assert "Gaps" not in "".join(p.text for p in doc.paragraphs)


def read_artifact(artifact):
    from docx import Document
    from pypdf import PdfReader

    path = Path(artifact.path)
    if artifact.format == "pdf":
        return "\n".join(p.extract_text() for p in PdfReader(path).pages)
    if artifact.format == "docx":
        return "\n".join(p.text for p in Document(path).paragraphs)
    return path.read_text()


def test_all_formats_include_projects_education_courses_languages(tmp_path):
    for artifact in export_approved_draft(workspace_id="ws1", draft=sample(), base_dir=tmp_path):
        text = read_artifact(artifact)
        for word in ("Projeto2", "Instituto Virtual", "Cloud Básico", "Português", "Comunicação"):
            assert word in text


def test_no_gaps_or_keywords_in_exports(tmp_path):
    draft = sample()
    draft.content.keywords = ["SECRET"]
    for artifact in export_approved_draft(workspace_id="ws1", draft=draft, base_dir=tmp_path):
        text = read_artifact(artifact)
        for word in ("Gaps", "Keywords", "SECRET", "Kubernetes", "evidence_ref", "?"):
            assert word not in text


def test_all_exporters_share_view_model(tmp_path, monkeypatch):
    from services.exporters.templates.model import ResumeViewModel

    original = ResumeViewModel.__init__
    views = []

    def record(self, *args, **kwargs):
        kwargs["summary"] = "Somente no modelo compartilhado"
        original(self, *args, **kwargs)
        views.append(self)

    monkeypatch.setattr(ResumeViewModel, "__init__", record)
    artifacts = export_approved_draft(workspace_id="ws1", draft=sample(), base_dir=tmp_path)
    for artifact in artifacts:
        assert "Somente no modelo compartilhado" in read_artifact(artifact)
    assert len(views) == 3 and views[0] == views[1] == views[2]


def test_long_summary_preserved_on_two_pages(tmp_path):
    from pypdf import PdfReader

    draft = sample()
    draft.content.summary = "Linha\n" * 180 + "Fim"
    for artifact in export_approved_draft(workspace_id="ws1", draft=draft, base_dir=tmp_path):
        if artifact.format == "md":
            continue
        path = Path(artifact.path)
        if artifact.format == "docx":
            path = path.rename(tmp_path / "word.docx")
            rendered = pages(path)
        else:
            rendered = PdfReader(path).pages
        body = "".join(page.extract_text() for page in rendered)
        assert len(rendered) <= 2 and body.count("Linha") == 180 and "Fim" in body


def test_edge_zero_projects_omits_section(tmp_path):
    for a in export_approved_draft(workspace_id="ws1", draft=sample(0), base_dir=tmp_path):
        assert "projetos" not in read_artifact(a).lower()


def test_pdf_preview_bytes(tmp_path):
    from services.exporters.service import render_export_preview

    path = tmp_path / "a.pdf"
    make_pdf(path)
    data = render_export_preview(path, "pdf")
    assert data.startswith(b"%PDF") and data == path.read_bytes()
