from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from infra.db.models import AuditRecord

SENSITIVE_KEYS = {
    "password",
    "token",
    "secret",
    "api_key",
    "authorization",
    "content",
    "resume",
    "pii",
}


def _sanitize_metadata(metadata: dict[str, Any]) -> dict[str, Any]:
    clean: dict[str, Any] = {}
    for key, value in metadata.items():
        if key.lower() in SENSITIVE_KEYS:
            raise ValueError(f"Sensitive metadata key not allowed: {key}")
        clean[key] = value
    return clean


class AuditRepository:
    def __init__(self, session: Session):
        self.session = session

    def log(
        self,
        *,
        workspace_id: str,
        actor: str,
        action: str,
        entity_type: str,
        entity_id: str | None = None,
        version: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditRecord:
        record = AuditRecord(
            workspace_id=workspace_id,
            actor=actor,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            version=version,
            metadata_json=_sanitize_metadata(metadata or {}),
        )
        self.session.add(record)
        self.session.commit()
        self.session.refresh(record)
        return record

    def list_by_workspace(self, workspace_id: str) -> list[AuditRecord]:
        stmt = (
            select(AuditRecord)
            .where(AuditRecord.workspace_id == workspace_id)
            .order_by(AuditRecord.id)
        )
        return list(self.session.scalars(stmt).all())
