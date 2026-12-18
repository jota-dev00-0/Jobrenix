from __future__ import annotations

from typing import Any, TypedDict


class WorkflowState(TypedDict, total=False):
    run_id: str
    workspace_id: str
    profile_id: str
    job_query: dict[str, Any]
    selected_job_id: str
    job_ids: list[str]
    analysis: dict[str, Any]
    match: dict[str, Any]
    evidence_ids: list[str]
    draft: dict[str, Any]
    draft_id: str
    validation_ok: bool
    validation_issues: list[str]
    export_paths: list[str]
    step: str
