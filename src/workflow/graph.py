from __future__ import annotations

from pathlib import Path
from typing import Any, cast

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from domain.models import CandidateEvidence, CandidateProfile, Job
from infra.llm.provider import LLMProvider
from services.document_export import export_document
from services.job_analyzer import JobAnalysis, analyze_job
from services.matching import assess_match
from services.resume_generator import generate_resume_draft
from services.resume_validator import validate_resume_draft
from services.skill_loader import SkillRef
from workflow.state import WorkflowState

_CHECKPOINTER = MemorySaver()


def _deterministic_draft_id(run_id: str) -> str:
    return f"draft:{run_id}"


def run_resume_workflow(
    *,
    session: Any,
    run_id: str,
    workspace_id: str,
    profile: CandidateProfile,
    job: Job,
    evidence: list[CandidateEvidence],
    llm: LLMProvider,
    skill: SkillRef,
    base_dir: str | Path = "data/workspaces",
    interrupt_after: str | None = None,  # kept for API compatibility; idempotency is deterministic
) -> WorkflowState:
    """Run an idempotent resume workflow for a single job."""

    def analyze_node(state: WorkflowState) -> WorkflowState:
        analysis = analyze_job(text=job.description or job.title, llm=llm)
        return {"analysis": analysis.model_dump(mode="json"), "step": "analyzed"}

    def match_node(state: WorkflowState) -> WorkflowState:
        analysis = JobAnalysis.model_validate(state["analysis"])
        result = assess_match(
            assessment_id=f"match:{run_id}",
            workspace_id=workspace_id,
            job_id=job.id,
            profile=profile,
            evidences=evidence,
            required_items=analysis.required_skills or job.requirements,
            nice_to_have=analysis.nice_to_have,
            responsibilities=analysis.responsibilities,
        )
        return {"match": result.model_dump(mode="json"), "step": "matched"}

    def generate_node(state: WorkflowState) -> WorkflowState:
        analysis = JobAnalysis.model_validate(state["analysis"])
        draft = generate_resume_draft(
            profile=profile,
            job=job,
            analysis=analysis,
            evidence=evidence,
            skill=skill,
            llm=llm,
        )
        draft = draft.model_copy(update={"id": _deterministic_draft_id(run_id), "approved": True})
        return {"draft": draft.model_dump(mode="json"), "draft_id": draft.id, "step": "generated"}

    def validate_node(state: WorkflowState) -> WorkflowState:
        from domain.models import ResumeDraft

        draft = ResumeDraft.model_validate(state["draft"])
        report = validate_resume_draft(draft=draft, profile=profile, evidence=evidence)
        status = "validated" if report.ok else "invalid"
        return {"validation_ok": report.ok, "validation_issues": report.issues, "step": status}

    def export_node(state: WorkflowState) -> WorkflowState:
        from domain.models import ResumeDraft

        draft = ResumeDraft.model_validate(state["draft"])
        if not state.get("validation_ok", False):
            return {"step": "blocked_export", "export_paths": []}
        paths: list[str] = []
        for fmt in ("md", "pdf", "docx"):
            artifact = export_document(
                workspace_id=workspace_id, draft=draft, profile=profile, fmt=fmt, base_dir=base_dir
            )
            paths.append(artifact.path)
        return {"export_paths": list(dict.fromkeys(paths)), "step": "exported"}

    builder: StateGraph[WorkflowState] = StateGraph(WorkflowState)
    builder.add_node("analyze", analyze_node)
    builder.add_node("match", match_node)
    builder.add_node("generate", generate_node)
    builder.add_node("validate", validate_node)
    builder.add_node("export", export_node)
    builder.add_edge(START, "analyze")
    builder.add_edge("analyze", "match")
    builder.add_edge("match", "generate")
    builder.add_edge("generate", "validate")
    builder.add_edge("validate", "export")
    builder.add_edge("export", END)

    graph = builder.compile(checkpointer=_CHECKPOINTER)
    config: dict[str, Any] = {"configurable": {"thread_id": run_id}}
    initial: WorkflowState = {
        "run_id": run_id,
        "workspace_id": workspace_id,
        "profile_id": profile.id,
        "selected_job_id": job.id,
        "step": "started",
    }
    # interrupt_after intentionally not used (deterministic rerun is the idempotency contract)
    result = graph.invoke(initial, config=cast(Any, config))
    return cast(WorkflowState, result)
