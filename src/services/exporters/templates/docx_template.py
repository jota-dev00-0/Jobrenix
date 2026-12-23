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
        heading = doc.add_paragraph()
        heading.add_run(title + ":").bold = True
        heading.paragraph_format.keep_with_next = True
        if title in ("Habilidades técnicas", "Idiomas"):
            doc.add_paragraph(" | ".join(items))
            continue
        for item in items:
            p = doc.add_paragraph(
                style="List Bullet" if title == "Habilidades Interpessoais" else None
            )
            first, _, details = item.partition("\n")
            p.add_run(("- " if title in ("Cursos", "Formação") else "") + first)
            if details:
                p.add_run("\n" + details).italic = title == "Formação"
    doc.save(str(path))
    return path
