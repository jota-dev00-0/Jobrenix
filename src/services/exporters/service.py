from __future__ import annotations

from pathlib import Path

from domain.models import ExportedDocument, ResumeDraft
from services.document_export import export_document


def export_approved_draft(
    *,
    workspace_id: str,
    draft: ResumeDraft,
    base_dir: str | Path = "data/workspaces",
) -> list[ExportedDocument]:
    if not draft.approved:
        raise ValueError("draft must be approved before export")
    artifacts: list[ExportedDocument] = []
    for fmt in ("md", "pdf", "docx"):
        artifacts.append(
            export_document(workspace_id=workspace_id, draft=draft, fmt=fmt, base_dir=base_dir)
        )
    return artifacts
