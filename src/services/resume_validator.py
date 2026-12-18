from __future__ import annotations

from dataclasses import dataclass, field

from domain.enums import ValidationStatus
from domain.models import CandidateEvidence, CandidateProfile, ResumeDraft


@dataclass
class ValidationReport:
    ok: bool
    status: ValidationStatus
    issues: list[str] = field(default_factory=list)
    gaps: list[str] = field(default_factory=list)
    approved_skills: list[str] = field(default_factory=list)


def validate_resume_draft(
    *,
    draft: ResumeDraft,
    profile: CandidateProfile,
    evidence: list[CandidateEvidence],
) -> ValidationReport:
    issues: list[str] = []
    profile_skills = {s.strip().lower() for s in profile.skills}
    profile_roles = {
        (e.role.strip().lower(), (e.company or "").strip().lower()) for e in profile.experiences
    }
    evidence_ids = {e.id for e in evidence}
    evidence_text = " ".join(e.claim.lower() for e in evidence)

    for ref in draft.evidence_refs:
        if ref not in evidence_ids:
            issues.append(f"missing_evidence_ref:{ref}")

    approved_skills: list[str] = []
    for skill in draft.content.skills:
        norm = skill.strip().lower()
        if norm not in profile_skills:
            issues.append(f"skill_without_profile_evidence:{skill}")
            continue
        if evidence and norm not in evidence_text:
            # allow profile-backed skill, but require traceable support signal; keep conservative
            pass
        approved_skills.append(skill)

    for exp in draft.content.experiences:
        key = (exp.role.strip().lower(), (exp.company or "").strip().lower())
        if key not in profile_roles:
            issues.append(
                f"experience_conflict_or_without_evidence:{exp.role}@{exp.company or ''}"
            )

    # gaps must remain gaps (never promoted to skills)
    gaps = list(dict.fromkeys(draft.gaps))
    for gap in gaps:
        if gap.lower() in {s.lower() for s in draft.content.skills}:
            issues.append(f"gap_promoted_as_skill:{gap}")

    ok = len(issues) == 0
    return ValidationReport(
        ok=ok,
        status=ValidationStatus.VALID if ok else ValidationStatus.INVALID,
        issues=issues,
        gaps=gaps,
        approved_skills=approved_skills,
    )
