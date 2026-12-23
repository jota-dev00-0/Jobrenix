from pathlib import Path

import pytest
from docx import Document

from core.workspace import resolve_workspace
from services.profile_import import ResumeImportError, import_resume


def _make_docx(path: Path, text: str) -> None:
    doc = Document()
    doc.add_paragraph(text)
    doc.save(path)


def _make_pdf(path: Path, text: str) -> None:
    # Minimal PDF with extractable text for parser tests.
    content = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET"
    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        (
            b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n"
        ),
        f"4 0 obj << /Length {len(content)} >> stream\n{content}\nendstream endobj\n".encode(),
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    ]
    out = b"%PDF-1.4\n"
    xref = [b"0000000000 65535 f \n"]
    for obj in objects:
        xref.append(f"{len(out):010d} 00000 n \n".encode())
        out += obj
    xref_pos = len(out)
    out += f"xref\n0 {len(xref)}\n".encode() + b"".join(xref)
    out += f"trailer << /Size {len(xref)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode()
    path.write_bytes(out)


def test_import_valid_docx(tmp_path: Path) -> None:
    ws = resolve_workspace(tmp_path / "ws")
    file = ws.uploads_dir / "resume.docx"
    _make_docx(file, "Jane Doe Python developer")
    imported = import_resume(
        ws,
        file,
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    assert "Jane Doe" in imported.text


def test_import_valid_pdf(tmp_path: Path) -> None:
    ws = resolve_workspace(tmp_path / "ws")
    file = ws.uploads_dir / "resume.pdf"
    _make_pdf(file, "Jane Doe")
    imported = import_resume(ws, file, content_type="application/pdf")
    assert imported.extension == ".pdf"
    assert "Jane Doe" in imported.text


def test_reject_invalid_extension(tmp_path: Path) -> None:
    ws = resolve_workspace(tmp_path / "ws")
    file = ws.uploads_dir / "resume.txt"
    file.write_text("hi")
    with pytest.raises(ResumeImportError):
        import_resume(ws, file)


def test_reject_mismatch_mime(tmp_path: Path) -> None:
    ws = resolve_workspace(tmp_path / "ws")
    file = ws.uploads_dir / "resume.docx"
    _make_docx(file, "Jane Doe")
    with pytest.raises(ResumeImportError):
        import_resume(ws, file, content_type="application/pdf")


def test_reject_large_file(tmp_path: Path) -> None:
    ws = resolve_workspace(tmp_path / "ws")
    file = ws.uploads_dir / "resume.docx"
    _make_docx(file, "Jane Doe")
    with pytest.raises(ResumeImportError):
        import_resume(ws, file, max_bytes=10)


def test_reject_outside_workspace(tmp_path: Path) -> None:
    ws = resolve_workspace(tmp_path / "ws")
    outside = tmp_path / "resume.docx"
    _make_docx(outside, "Jane Doe")
    with pytest.raises(ValueError):
        import_resume(ws, outside)


def test_normalizes_ligatures(tmp_path: Path) -> None:
    from services.profile_import import extract_text

    path = tmp_path / "sample.docx"
    _make_docx(path, "ﬁ ﬀ ﬂ ﬃ")
    assert extract_text(path) == "fi ff fl ffi"
