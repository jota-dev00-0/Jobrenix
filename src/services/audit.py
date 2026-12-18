from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from infra.db.models import AuditRecord, SkillExecutionRecord


@dataclass
class AuditInfo:
    actor: str = "local_workflow"
    action: str = ""
    entity_type: str = ""
    entity_id: str | None = None
    details: dict[str, Any] = field(default_factory=dict)


def audit_skill_execution(
    *,
    skill_name: str,
    skill_version_hash: str,
    workspace_id: str,
    run_id: str,
    status: str,
    references: dict[str, Any] | None = None,
) -> SkillExecutionRecord:
    record = SkillExecutionRecord(
        id=f"skill_exec_{run_id}",
        workspace_id=workspace_id,
        skill_name=skill_name,
        skill_version_hash=skill_version_hash,
        schema_version="resume_generator",
        status=status,
        references_json=references or {},
    )
    return record


def audit_export_approval(
    *,
    draft_id: str,
    workspace_id: str,
    approved: bool,
    exported_formats: list[str],
) -> AuditRecord:
    record = AuditRecord(
        workspace_id=workspace_id,
        actor="local_workflow",
        action="export_approval",
        entity_type="resume_draft",
        entity_id=draft_id,
        metadata_json={
            "approved": approved,
            "exported_formats": exported_formats,
        },
    )
    return record
