from __future__ import annotations

from sqlalchemy.orm import Session

from domain.models import ToolExecution
from infra.db.models import ToolExecutionRecord
from infra.sources.base import sanitize_parameters


class ToolExecutionRepository:
    def __init__(self, session: Session):
        self.session = session

    def log(self, execution: ToolExecution) -> ToolExecution:
        record = ToolExecutionRecord(
            id=execution.id,
            workspace_id=execution.workspace_id,
            tool=execution.tool,
            status=execution.status,
            parameters_json=sanitize_parameters(execution.parameters),
            result_summary=execution.result_summary,
            error=execution.error[:300] if execution.error else None,
        )
        self.session.add(record)
        self.session.commit()
        return execution
