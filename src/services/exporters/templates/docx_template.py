from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.shared import Cm, Pt

from .model import ResumeViewModel
from .sections import contacts, join, sections


def render_docx(vm: ResumeViewModel, path: Path) -> Path:
    doc = Document()
    page = doc.sections[0]
    page.page_width, page.page_height = Cm(21), Cm(29.7)
    page.left_margin = page.right_margin = page.top_margin = page.bottom_margin = Cm(2)
    normal = doc.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(11)
    normal.paragraph_format.line_spacing = 1.0
    blocks = sections(vm)
    normal.paragraph_format.space_after = Pt(3 if sum(map(len, blocks.values())) > 20 else 7)

    def centered(text):
        p = doc.add_paragraph(text)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        return p

    if vm.full_name:
        name = centered(vm.full_name).runs[0]
        name.bold = name.underline = True
        name.font.size = Pt(16)
    if contacts(vm):
        centered(" | ".join(contacts(vm)))
    if vm.target_role or vm.summary:
        obj = doc.add_paragraph()
        obj.paragraph_format.tab_stops.add_tab_stop(Cm(8.5), WD_TAB_ALIGNMENT.CENTER)
        obj.add_run("Objetivo:").bold = True
        obj.add_run("\t" + (" | ".join(vm.objective_levels) or vm.target_role or "")).bold = True
        body = join(vm.target_role if vm.objective_levels else None, vm.summary)
        if body:
            centered(body)
    for title, items in blocks.items():
        if title == "Idiomas" and vm.skills:
            doc.add_paragraph("Idioma: " + " | ".join(items))
            continue
        heading = doc.add_paragraph()
        label = {
            "Habilidades técnicas": "Habilidades",
            "Habilidades Interpessoais": "Habilidades Interpessoais (Soft Skills)",
        }.get(title, title)
        heading.add_run(label + ":").bold = True
        heading.paragraph_format.keep_with_next = True
        if title in ("Habilidades técnicas", "Idiomas"):
            prefix = "Tech Skills: " if title == "Habilidades técnicas" else "Idioma: "
            doc.add_paragraph(prefix + " | ".join(items))
            continue
        for item in items:
            p = doc.add_paragraph(
                style="List Bullet" if title == "Habilidades Interpessoais" else None
            )
            first, _, details = item.partition("\n")
            p.add_run(("- " if title in ("Cursos", "Formação") else "") + first)
            if details:
                p.add_run("\n" + details).italic = title == "Formação"
    # Measure rendered pages so long summaries also fit, without dropping paragraphs.
    doc.save(str(path))
    import subprocess
    import tempfile

    from pypdf import PdfReader

    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for size in (11, 10, 9, 8, 7, 6, 5):
            for paragraph in doc.paragraphs:
                paragraph.paragraph_format.space_after = Pt(0 if size < 11 else 3)
                if size < 11:
                    paragraph.paragraph_format.line_spacing = Pt(size + 1)
                    for run in paragraph.runs:
                        run.font.size = Pt(size)
            doc.save(str(path))
            subprocess.run(
                [
                    "libreoffice",
                    "-env:UserInstallation=" + (root / "lo").as_uri(),
                    "--headless",
                    "--convert-to",
                    "pdf",
                    "--outdir",
                    str(root),
                    str(path),
                ],
                check=True,
                capture_output=True,
                timeout=45,
            )
            if len(PdfReader(root / path.with_suffix(".pdf").name).pages) <= 2:
                break
        else:
            raise ValueError("Conteúdo extenso demais para duas páginas legíveis.")
    return path
