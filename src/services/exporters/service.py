from __future__ import annotations

import textwrap
from io import BytesIO
from pathlib import Path

from docx import Document
from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader

from domain.models import CandidateProfile, ExportedDocument, ResumeDraft
from services.document_export import export_document


def export_approved_draft(
    *,
    workspace_id: str,
    draft: ResumeDraft,
    profile: CandidateProfile | None = None,
    base_dir: str | Path = "data/workspaces",
) -> list[ExportedDocument]:
    if not draft.approved:
        raise ValueError("draft must be approved before export")
    artifacts: list[ExportedDocument] = []
    for fmt in ("md", "pdf", "docx"):
        artifacts.append(
            export_document(
                workspace_id=workspace_id, draft=draft, profile=profile, fmt=fmt, base_dir=base_dir
            )
        )
    return artifacts


def _font(size: int):
    candidates = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    )
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def _render_text_image(text: str, title: str) -> bytes:
    width = 900
    margin = 36
    line_height = 26
    title_font = _font(22)
    body_font = _font(15)
    lines: list[str] = []
    for raw_line in text.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            lines.append("")
            continue
        wrapped = textwrap.wrap(stripped, width=105) or [stripped]
        lines.extend(wrapped)
    lines = lines[:110]
    height = max(320, margin * 2 + line_height * (len(lines) + 2))
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    draw.text((margin, margin), title, fill=(15, 23, 42), font=title_font)
    y = margin + line_height * 2
    for line in lines:
        draw.text((margin, y), line, fill=(30, 41, 59), font=body_font)
        y += line_height
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def render_export_preview(path: Path, fmt: str) -> bytes:
    if fmt == "pdf":
        reader = PdfReader(str(path))
        text = "\n".join(page.extract_text() or "" for page in reader.pages[:2])
        return _render_text_image(text, "Prévia do PDF")
    if fmt == "docx":
        document = Document(str(path))
        lines = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
        return _render_text_image("\n".join(lines[:110]), "Prévia do DOCX")
    raise ValueError("unsupported preview format")
