from __future__ import annotations

from uuid import uuid4

from domain.enums import EvidenceSourceType
from domain.models import CandidateEvidence, CandidateProfile


def build_profile_evidence(profile: CandidateProfile) -> list[CandidateEvidence]:
    evidence: list[CandidateEvidence] = []
    seen: set[str] = set()

    def add(claim: str, source_ref: str) -> None:
        normalized = claim.strip()
        if not normalized:
            return
        key = normalized.lower()
        if key in seen:
            return
        seen.add(key)
        evidence.append(
            CandidateEvidence(
                id=str(uuid4()),
                workspace_id=profile.workspace_id,
                profile_version=profile.version,
                claim=normalized,
                source_type=EvidenceSourceType.RESUME,
                source_ref=source_ref,
                verified=True,
            )
        )

    if profile.summary:
        add(profile.summary, f"profile:{profile.id}#summary")
    for skill in profile.skills:
        add(f"Skill: {skill}", f"profile:{profile.id}#skill:{skill}")
    for idx, exp in enumerate(profile.experiences):
        base = f"{exp.role} at {exp.company}".strip()
        add(base, f"profile:{profile.id}#exp:{idx}")
        if exp.description:
            add(f"{base} - {exp.description}", f"profile:{profile.id}#exp:{idx}:desc")
        for aidx, achievement in enumerate(exp.achievements):
            add(f"{base} - {achievement}", f"profile:{profile.id}#exp:{idx}:ach:{aidx}")
    for idx, proj in enumerate(profile.projects):
        add(
            f"Project: {proj.name}. {proj.description or ''}".strip(),
            f"profile:{profile.id}#proj:{idx}",
        )
        for tech in proj.technologies:
            add(f"Project {proj.name} used {tech}", f"profile:{profile.id}#proj:{idx}:tech:{tech}")
    for cert in profile.certifications:
        add(f"Certification: {cert}", f"profile:{profile.id}#cert:{cert}")
    for lang in profile.languages:
        add(f"Language: {lang}", f"profile:{profile.id}#lang:{lang}")

    return evidence
