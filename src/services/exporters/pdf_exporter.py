from __future__ import annotations

from pathlib import Path

from fpdf import FPDF

from domain.models import ResumeDraft
from services.exporters.md_exporter import render_md


def export_pdf(draft: ResumeDraft, path: Path) -> Path:
    text = render_md(draft)
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    epw = pdf.w - pdf.l_margin - pdf.r_margin
    for line in text.splitlines() or [""]:
        safe = line.encode("latin-1", "replace").decode("latin-1")
        pdf.multi_cell(epw, 6, safe if safe else " ")
    pdf.output(str(path))
    return path
