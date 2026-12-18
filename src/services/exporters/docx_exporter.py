from __future__ import annotations

from pathlib import Path

from docx import Document

from domain.models import ResumeDraft


def export_docx(draft: ResumeDraft, path: Path) -> Path:
    c = draft.content
    doc = Document()
    doc.add_heading(c.target_role or "Resume", 0)
    if c.summary:
        doc.add_paragraph(c.summary)
    doc.add_heading("Skills", level=1)
    doc.add_paragraph(", ".join(c.skills) or "(none)")
    doc.add_heading("Experiences", level=1)
    for exp in c.experiences:
        doc.add_paragraph(f"{exp.role} - {exp.company}", style="List Bullet")
        if exp.description:
            doc.add_paragraph(exp.description, style="List Bullet 2")
        for b in exp.achievements:
            doc.add_paragraph(b, style="List Bullet 2")
    if draft.gaps:
        doc.add_heading("Gaps (no evidence)", level=1)
        for g in draft.gaps:
            doc.add_paragraph(g, style="List Bullet")
    doc.save(str(path))
    return path
