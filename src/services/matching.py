from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from domain.models import CandidateEvidence, CandidateProfile, MatchAssessment

DEFAULT_CONFIG = {
    "weights": {"required_skill": 2.0, "responsibility": 1.0, "nice_to_have": 0.5},
    "thresholds": {"strong": 0.75, "partial": 0.4},
}


def load_matching_config(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    if not p.exists():
        return DEFAULT_CONFIG.copy()
    data = yaml.safe_load(p.read_text()) or {}
    cfg = DEFAULT_CONFIG.copy()
    cfg["weights"] = {**DEFAULT_CONFIG["weights"], **(data.get("weights") or {})}
    cfg["thresholds"] = {**DEFAULT_CONFIG["thresholds"], **(data.get("thresholds") or {})}
    return cfg


def _profile_text(profile: CandidateProfile, evidences: list[CandidateEvidence]) -> str:
    parts: list[str] = [profile.summary or ""]
    parts.extend(profile.skills)
    for exp in profile.experiences:
        parts.append(exp.role)
        parts.append(exp.company)
        parts.append(exp.description or "")
        parts.extend(exp.achievements)
    for proj in profile.projects:
        parts.append(proj.name)
        parts.append(proj.description or "")
        parts.extend(proj.technologies)
    for edu in profile.education:
        parts.append(edu.institution)
        parts.append(edu.degree or "")
    parts.extend(profile.certifications)
    parts.extend(profile.languages)
    parts.extend(e.claim for e in evidences)
    return "\n".join(p.lower() for p in parts if p)


def _contains_requirement(haystack: str, requirement: str) -> bool:
    req = requirement.lower().strip()
    if not req:
        return False
    # token/substring heuristic; deterministic and explainable
    return req in haystack or all(token in haystack for token in req.split()[:3])


def assess_match(
    *,
    assessment_id: str,
    workspace_id: str,
    job_id: str,
    profile: CandidateProfile,
    evidences: list[CandidateEvidence],
    required_items: list[str],
    nice_to_have: list[str] | None = None,
    responsibilities: list[str] | None = None,
    config_path: str | Path = "config/matching.yaml",
) -> MatchAssessment:
    cfg = load_matching_config(config_path)
    weights = cfg["weights"]
    haystack = _profile_text(profile, evidences)
    matched: list[str] = []
    gaps: list[str] = []
    justifications: list[str] = []
    total = 0.0
    earned = 0.0

    def eval_items(items: list[str], kind: str, weight: float) -> None:
        nonlocal total, earned
        for item in items:
            total += weight
            if _contains_requirement(haystack, item):
                earned += weight
                matched.append(f"{kind}:{item}")
                justifications.append(f"Matched {kind} '{item}' based on profile/evidence text.")
            else:
                gaps.append(f"{kind}:{item}")
                justifications.append(f"Gap for {kind} '{item}': no supporting evidence found.")

    eval_items(required_items, "required", float(weights["required_skill"]))
    eval_items(responsibilities or [], "responsibility", float(weights["responsibility"]))
    eval_items(nice_to_have or [], "nice_to_have", float(weights["nice_to_have"]))

    score = round((earned / total), 4) if total else 0.0
    # explicit: score is explainable coverage, not hiring probability
    justifications.append(
        "Score is weighted evidence coverage (not a hiring probability)."
    )
    return MatchAssessment(
        id=assessment_id,
        workspace_id=workspace_id,
        job_id=job_id,
        profile_version=profile.version,
        score=score,
        matched=matched,
        gaps=gaps,
        justifications=justifications,
    )
