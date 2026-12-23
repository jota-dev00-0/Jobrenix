from __future__ import annotations

import hashlib
from pathlib import Path
from uuid import uuid4

from domain.models import CandidateProfile, ExportedDocument, ResumeDraft
from services.exporters.docx_exporter import export_docx
from services.exporters.md_exporter import export_md
from services.exporters.pdf_exporter import export_pdf


def _safe_stem(name: str) -> str:
    cleaned = "".join(
        ch for ch in name.lower().strip().replace(" ", "-") if ch.isalnum() or ch in "-_"
    )
    return cleaned or "document"


def export_document(
    *,
    workspace_id: str,
    draft: ResumeDraft,
    profile: CandidateProfile | None = None,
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

    exporters = {"md": export_md, "docx": export_docx, "pdf": export_pdf}
    exporters[fmt_norm](draft, path, profile)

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
