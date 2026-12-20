from __future__ import annotations

import shutil
from pathlib import Path

from sqlalchemy import delete
from sqlalchemy.orm import Session

from core.workspace import WorkspaceContext
from infra.db.models import (
    ApplicationRecordDB,
    AuditRecord,
    DraftRecord,
    EvidenceEmbeddingRecord,
    EvidenceRecord,
    ExportRecord,
    JobRecord,
    ProfileRecord,
    SkillExecutionRecord,
    ToolExecutionRecord,
)


def _clear_directory(path: Path) -> None:
    if not path.exists():
        return
    for child in path.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()


def delete_workspace_data(
    *, session: Session, workspace: WorkspaceContext, workspace_id: str
) -> None:
    for model in (
        EvidenceEmbeddingRecord,
        EvidenceRecord,
        ProfileRecord,
        JobRecord,
        DraftRecord,
        ExportRecord,
        ApplicationRecordDB,
        ToolExecutionRecord,
        SkillExecutionRecord,
        AuditRecord,
    ):
        session.execute(delete(model).where(model.workspace_id == workspace_id))
    session.commit()

    for directory in (
        workspace.uploads_dir,
        workspace.exports_dir,
        workspace.data_dir,
        workspace.logs_dir,
    ):
        # ensure directory is inside workspace root
        resolved = directory.resolve()
        root = workspace.root.resolve()
        resolved.relative_to(root)
        _clear_directory(directory)
