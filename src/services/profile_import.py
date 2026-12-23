from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from pathlib import Path

from docx import Document
from pypdf import PdfReader

from core.workspace import WorkspaceContext, enforce_workspace_path

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


@dataclass(frozen=True)
class ImportedResume:
    path: Path
    extension: str
    size_bytes: int
    text: str


class ResumeImportError(ValueError):
    pass


def _sniff_mime(path: Path) -> str | None:
    head = path.read_bytes()[:8]
    if head.startswith(b"%PDF-"):
        return "application/pdf"
    if head.startswith(b"PK\x03\x04"):
        return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return None


def validate_upload(path: Path, *, content_type: str | None, max_bytes: int) -> str:
    ext = path.suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ResumeImportError(f"Unsupported file extension: {ext}")
    size = path.stat().st_size
    if size <= 0:
        raise ResumeImportError("File is empty")
    if size > max_bytes:
        raise ResumeImportError(f"File exceeds max size of {max_bytes} bytes")
    sniffed = _sniff_mime(path)
    if sniffed is None:
        raise ResumeImportError("File content does not match supported formats")
    if content_type and content_type not in ALLOWED_MIME_TYPES:
        raise ResumeImportError(f"Unsupported MIME type: {content_type}")
    if content_type and content_type != sniffed:
        raise ResumeImportError("MIME type does not match file content")
    return ext


def extract_text(path: Path) -> str:
    ext = path.suffix.lower()
    try:
        if ext == ".pdf":
            reader = PdfReader(str(path))
            text = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
        elif ext == ".docx":
            doc = Document(str(path))
            text = "\n".join(p.text for p in doc.paragraphs).strip()
        else:
            raise ResumeImportError(f"Unsupported file extension: {ext}")
    except ResumeImportError:
        raise
    except Exception as exc:
        raise ResumeImportError(f"Could not parse resume file: {exc}") from exc
    if not text:
        raise ResumeImportError("No extractable text found in file")
    return unicodedata.normalize("NFKC", text)


def import_resume(
    workspace: WorkspaceContext,
    source_path: str | Path,
    *,
    content_type: str | None = None,
    max_bytes: int = 10 * 1024 * 1024,
) -> ImportedResume:
    safe_path = enforce_workspace_path(workspace, source_path)
    if not safe_path.exists() or not safe_path.is_file():
        raise ResumeImportError("File not found")
    ext = validate_upload(safe_path, content_type=content_type, max_bytes=max_bytes)
    text = extract_text(safe_path)
    return ImportedResume(
        path=safe_path,
        extension=ext,
        size_bytes=safe_path.stat().st_size,
        text=text,
    )
