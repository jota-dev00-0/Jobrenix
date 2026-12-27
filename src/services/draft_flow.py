from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import uuid4

from core.config import load_settings
from core.workspace import resolve_workspace
from domain.enums import ValidationStatus
from domain.models import CandidateEvidence, CandidateProfile, Job, ResumeDraft
from infra.db.models import DraftRecord
from infra.embeddings.provider import build_embedding_provider
from infra.job_service_client import JobServiceError, build_job_service_client
from infra.llm.provider import LLMProvider, build_llm
from infra.repositories.audit_repo import AuditRepository
from infra.repositories.draft_repo import DraftRepository
from infra.repositories.job_repo import JobRepository
from infra.repositories.profile_repo import ProfileRepository
from services.audit import audit_skill_execution
from services.evidence_builder import build_profile_evidence
from services.exporters.service import export_approved_draft
from services.job_analysis_store import get_or_analyze_job
from services.matching import assess_match
from services.rag import index_evidence, retrieve_evidence
from services.resume_generator import generate_resume_draft
from services.resume_validator import ValidationReport, validate_resume_draft
from services.skill_loader import load_skill


@dataclass
class DraftGenerationResult:
    draft: ResumeDraft
    validation: ValidationReport
    analysis: dict[str, Any]
    match: dict[str, Any]
    evidence_used: list[dict[str, Any]]


class DraftFlowError(ValueError):
    pass


class NotFoundError(DraftFlowError):
    pass


class InvalidStateError(DraftFlowError):
    pass


def _default_skill_path() -> Path:
    return Path(__file__).resolve().parents[2] / "skills" / "career_resume_optimizer" / "SKILL.md"


def _workspace_for_exports(workspace_id: str) -> Path:
    settings = load_settings()
    resolve_workspace(settings.workspace_root / workspace_id)
    return settings.workspace_root


def _llm_for_generation(*, job: Job, profile: CandidateProfile) -> LLMProvider:
    skills = [s for s in profile.skills if s][:6]
    experiences = [e.model_dump(mode="json") for e in profile.experiences[:3]]
    summary = profile.summary or f"Professional focused on {job.title}."
    payload = {
        "content": {
            "target_role": job.title,
            "summary": summary,
            "experiences": experiences,
            "projects": [p.model_dump(mode="json") for p in profile.projects],
            "skills": skills or job.requirements[:3],
            "education": [e.model_dump(mode="json") for e in profile.education[:2]],
            "certifications": profile.certifications[:5],
            "languages": profile.languages[:5],
            "keywords": (job.requirements or skills)[:10],
        }
    }
    return build_llm(mock_payload=payload)


def _ensure_profile(db, *, workspace_id: str, profile_id: str) -> CandidateProfile:
    profile = ProfileRepository(db).get_latest(workspace_id=workspace_id, profile_id=profile_id)
    if profile is None:
        raise NotFoundError("Profile not found")
    if not profile.confirmed:
        raise InvalidStateError("Profile must be confirmed before draft generation")
    return profile


def _ensure_job(db, *, workspace_id: str, job_id: str) -> Job:
    job = JobRepository(db).get(workspace_id=workspace_id, job_id=job_id)
    if job is None:
        try:
            remote = build_job_service_client().get(workspace_id=workspace_id, job_id=job_id)
        except JobServiceError as exc:
            raise DraftFlowError(str(exc.detail)) from exc
        if remote is None:
            raise NotFoundError("Job not found")
        remote["raw_metadata"] = {**remote.get("raw_metadata", {}), "job_service": True}
        job = Job.model_validate(remote)
    return job


def _collect_evidence(
    db, *, profile: CandidateProfile, job: Job, analysis_requirements: list[str]
) -> list[CandidateEvidence]:
    profile_repo = ProfileRepository(db)
    existing = profile_repo.list_evidence(
        workspace_id=profile.workspace_id, profile_version=profile.version
    )
    if not existing:
        for ev in build_profile_evidence(profile):
            profile_repo.save_evidence(ev)
        existing = profile_repo.list_evidence(
            workspace_id=profile.workspace_id, profile_version=profile.version
        )

    provider = build_embedding_provider()
    for ev in existing:
        try:
            index_evidence(session=db, provider=provider, evidence=ev)
        except Exception:
            db.rollback()
            break

    query = " ".join([job.title, job.description or "", " ".join(analysis_requirements)]).strip()
    if not query:
        return existing
    try:
        snippets = retrieve_evidence(
            session=db,
            provider=provider,
            workspace_id=profile.workspace_id,
            profile_version=profile.version,
            query=query,
            k=12,
        )
    except Exception:
        db.rollback()
        return existing
    if not snippets:
        return existing
    by_id = {e.id: e for e in existing}
    ranked = [by_id[s.evidence_id] for s in snippets if s.evidence_id in by_id]
    seen = {e.id for e in ranked}
    ranked.extend([e for e in existing if e.id not in seen])
    return ranked


def generate_and_store_draft(
    db,
    *,
    workspace_id: str,
    profile_id: str,
    job_id: str,
) -> DraftGenerationResult:
    profile = _ensure_profile(db, workspace_id=workspace_id, profile_id=profile_id)
    job = _ensure_job(db, workspace_id=workspace_id, job_id=job_id)

    analysis = get_or_analyze_job(
        job, repo=JobRepository(db) if not job.raw_metadata.get("job_service") else None
    )
    evidence = _collect_evidence(
        db, profile=profile, job=job, analysis_requirements=analysis.required_skills
    )
    match = assess_match(
        assessment_id=f"match:{uuid4()}",
        workspace_id=workspace_id,
        job_id=job.id,
        profile=profile,
        evidences=evidence,
        required_items=analysis.required_skills or job.requirements,
        nice_to_have=analysis.nice_to_have,
        responsibilities=analysis.responsibilities,
        config_path=load_settings().matching_config_path,
    )
    skill = load_skill(_default_skill_path())
    draft = generate_resume_draft(
        profile=profile,
        job=job,
        analysis=analysis,
        evidence=evidence,
        skill=skill,
        llm=_llm_for_generation(job=job, profile=profile),
    )
    report = validate_resume_draft(draft=draft, profile=profile, evidence=evidence)
    draft = draft.model_copy(
        update={"validation_status": report.status, "approved": False, "gaps": report.gaps}
    )

    repo = DraftRepository(db)
    saved = repo.save(draft, validation_issues=report.issues)
    skill_execution = audit_skill_execution(
        skill_name=skill.name,
        skill_version_hash=skill.sha256,
        workspace_id=workspace_id,
        run_id=saved.id,
        status="success",
        references={
            "profile_id": profile.id,
            "profile_version": str(profile.version),
            "job_id": job.id,
        },
    )
    db.add(skill_execution)
    record = db.get(DraftRecord, saved.id)
    if record is not None:
        record.profile_id = profile.id
        db.commit()

    AuditRepository(db).log(
        workspace_id=workspace_id,
        actor="api",
        action="draft_generated",
        entity_type="resume_draft",
        entity_id=saved.id,
        version=saved.skill_version_hash,
        metadata={
            "profile_id": profile.id,
            "profile_version": profile.version,
            "job_id": job.id,
            "validation_status": report.status.value,
            "issue_count": len(report.issues),
            "gap_count": len(report.gaps),
        },
    )
    return DraftGenerationResult(
        draft=saved,
        validation=report,
        analysis=analysis.model_dump(mode="json"),
        match=match.model_dump(mode="json"),
        evidence_used=[
            {"id": e.id, "claim": e.claim, "source_ref": e.source_ref} for e in evidence[:12]
        ],
    )


def get_draft_payload(db, *, workspace_id: str, draft_id: str) -> dict[str, Any]:
    repo = DraftRepository(db)
    record = repo.get_record(draft_id=draft_id, workspace_id=workspace_id)
    if record is None:
        raise NotFoundError("Draft not found")
    draft = repo.get(draft_id=draft_id, workspace_id=workspace_id)
    assert draft is not None
    exports = repo.list_exports(draft_id=draft.id, workspace_id=workspace_id)
    return {
        "draft": draft.model_dump(mode="json"),
        "profile_id": record.profile_id,
        "validation": {
            "ok": record.validation_status == ValidationStatus.VALID.value,
            "status": record.validation_status,
            "issues": list(record.validation_issues_json or []),
            "gaps": list(record.gaps_json or []),
        },
        "exports": [e.model_dump(mode="json") for e in exports],
    }


def validate_and_store_draft(db, *, workspace_id: str, draft_id: str) -> dict[str, Any]:
    repo = DraftRepository(db)
    record = repo.get_record(draft_id=draft_id, workspace_id=workspace_id)
    if record is None:
        raise NotFoundError("Draft not found")
    draft = repo.get(draft_id=draft_id, workspace_id=workspace_id)
    assert draft is not None
    profile = ProfileRepository(db).get_latest(
        workspace_id=workspace_id, profile_id=record.profile_id
    )
    if profile is None:
        raise NotFoundError("Profile not found for draft")
    evidence = ProfileRepository(db).list_evidence(
        workspace_id=workspace_id, profile_version=draft.profile_version
    )
    report = validate_resume_draft(draft=draft, profile=profile, evidence=evidence)
    updated = draft.model_copy(update={"validation_status": report.status, "gaps": report.gaps})
    repo.save(updated, validation_issues=report.issues)
    AuditRepository(db).log(
        workspace_id=workspace_id,
        actor="api",
        action="draft_validated",
        entity_type="resume_draft",
        entity_id=draft.id,
        metadata={"status": report.status.value, "issue_count": len(report.issues)},
    )
    return get_draft_payload(db, workspace_id=workspace_id, draft_id=draft_id)


def approve_and_export_draft(db, *, workspace_id: str, draft_id: str) -> dict[str, Any]:
    repo = DraftRepository(db)
    record = repo.get_record(draft_id=draft_id, workspace_id=workspace_id)
    if record is None:
        raise NotFoundError("Draft not found")
    draft = repo.get(draft_id=draft_id, workspace_id=workspace_id)
    assert draft is not None

    profile = ProfileRepository(db).get_latest(
        workspace_id=workspace_id, profile_id=record.profile_id
    )
    if profile is None:
        raise NotFoundError("Profile not found for draft")
    evidence = ProfileRepository(db).list_evidence(
        workspace_id=workspace_id, profile_version=draft.profile_version
    )
    report = validate_resume_draft(draft=draft, profile=profile, evidence=evidence)
    if not report.ok:
        draft = draft.model_copy(
            update={"validation_status": report.status, "approved": False, "gaps": report.gaps}
        )
        repo.save(draft, validation_issues=report.issues)
        AuditRepository(db).log(
            workspace_id=workspace_id,
            actor="api",
            action="draft_export_blocked",
            entity_type="resume_draft",
            entity_id=draft.id,
            metadata={"status": report.status.value, "issue_count": len(report.issues)},
        )
        raise InvalidStateError("Draft validation failed; export blocked")

    approved = draft.model_copy(
        update={
            "approved": True,
            "validation_status": ValidationStatus.VALID,
            "gaps": report.gaps,
        }
    )
    repo.save(approved, validation_issues=[])
    base_dir = _workspace_for_exports(workspace_id)
    artifacts = export_approved_draft(
        workspace_id=workspace_id, draft=approved, profile=profile, base_dir=base_dir
    )
    repo.save_exports(artifacts)
    application = repo.save_application(
        workspace_id=workspace_id, job_id=approved.job_id, draft_id=approved.id, status="applied"
    )
    AuditRepository(db).log(
        workspace_id=workspace_id,
        actor="api",
        action="draft_approved_exported",
        entity_type="resume_draft",
        entity_id=approved.id,
        metadata={
            "approved": True,
            "export_formats": [a.format for a in artifacts],
            "application_id": application.id,
        },
    )
    return {
        "draft": approved.model_dump(mode="json"),
        "profile_id": record.profile_id,
        "application": {
            "id": application.id,
            "workspace_id": application.workspace_id,
            "job_id": application.job_id,
            "draft_id": application.draft_id,
            "status": application.status,
        },
        "exports": [a.model_dump(mode="json") for a in artifacts],
        "validation": {"ok": True, "status": "valid", "issues": [], "gaps": report.gaps},
    }
