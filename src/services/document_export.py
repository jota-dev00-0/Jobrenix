from __future__ import annotations

import hashlib
from pathlib import Path
from uuid import uuid4

from docx import Document
from fpdf import FPDF

from domain.models import ExportedDocument, ResumeDraft


def _safe_stem(name: str) -> str:
    cleaned = "".join(
        ch for ch in name.lower().strip().replace(" ", "-") if ch.isalnum() or ch in "-_"
    )
    return cleaned or "document"


def export_document(
    *,
    workspace_id: str,
    draft: ResumeDraft,
    fmt: str,
    base_dir: str | Path = "data/workspaces",
) -> ExportedDocument:
    fmt_norm = fmt.lower().lstrip(".")
    if fmt_norm not in {"md", "pdf", "docx"}:
        raise ValueError("unsupported export format")

    base = Path(base_dir).resolve()
    out_dir = (base / workspace_id / "documents").resolve()
    if not str(out_dir).startswith(str(base)):
        raise ValueError("workspace path escapes base directory")
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = _safe_stem(f"resume-{draft.content.target_role or draft.job_id}")
    path = out_dir / f"{stem}.{fmt_norm}"

    if fmt_norm == "md":
        content = _render_markdown(draft)
        path.write_text(content, encoding="utf-8")
    elif fmt_norm == "pdf":
        content = _render_markdown(draft)
        _write_pdf(path, content)
    else:
        _write_docx(path, draft)

    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    return ExportedDocument(
        id=str(uuid4()),
        workspace_id=workspace_id,
        draft_id=draft.id,
        format=fmt_norm,  # type: ignore[arg-type]
        path=str(path),
        sha256=sha,
        created_at=_now(),
    )


def _now():
    from datetime import UTC, datetime

    return datetime.now(UTC)


def _render_markdown(draft: ResumeDraft) -> str:
    c = draft.content
    lines = [f"# {c.target_role or 'Resume'}", "", c.summary or "", "", "## Skills"]
    lines.append(", ".join(c.skills) or "(none)")
    lines.extend(["", "## Experiences"])
    for exp in c.experiences:
        lines.append(f"- **{exp.role}** — {exp.company}")
        if exp.description:
            lines.append(f"  - {exp.description}")
        for b in exp.achievements:
            lines.append(f"  - {b}")
    if c.projects:
        lines.extend(["", "## Projects"])
        for p in c.projects:
            lines.append(f"- **{p.name}**")
            if p.description:
                lines.append(f"  - {p.description}")
            if p.technologies:
                lines.append(f"  - Tech: {', '.join(p.technologies)}")
    if draft.gaps:
        lines.extend(["", "## Gaps (no evidence)", *[f"- {g}" for g in draft.gaps]])
    if c.keywords:
        lines.extend(["", "## Keywords", ", ".join(c.keywords)])
    return "\n".join(lines).strip() + "\n"


def _write_pdf(path: Path, text: str) -> None:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    epw = pdf.w - pdf.l_margin - pdf.r_margin
    for line in text.splitlines() or [""]:
        safe = line.encode("latin-1", "replace").decode("latin-1")
        # avoid empty-string width edge cases in fpdf2
        pdf.multi_cell(epw, 6, safe if safe else " ")
    pdf.output(str(path))


def _write_docx(path: Path, draft: ResumeDraft) -> None:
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
