from pathlib import Path

import yaml

from .matching import match_evidence
from .requirements import Requirements

DEFAULT_WEIGHTS = {
    "required_skill": 2.0,
    "nice_to_have": 0.5,
    "role": 1.0,
    "seniority": 1.0,
    "work_model": 1.0,
}


def score_job(
    requirements: Requirements,
    evidence: list[str],
    *,
    role: str | None = None,
    seniority: str | None = None,
    work_model: str | None = None,
    partial: bool = False,
    config_path: str | Path = "config/matching.yaml",
) -> dict:
    config = yaml.safe_load(Path(config_path).read_text()) if Path(config_path).exists() else {}
    weights = {**DEFAULT_WEIGHTS, **(config or {}).get("weights", {})}
    items = [("required", x, weights["required_skill"]) for x in requirements.required]
    items += [("preferred", x, weights["nice_to_have"]) for x in requirements.preferred]
    items += [
        (kind, item, weights[kind])
        for kind, item in (("role", role), ("seniority", seniority), ("work_model", work_model))
        if item
    ]
    matched, gaps, justifications = [], [], []
    earned = total = 0.0
    for kind, item, weight in items:
        result = match_evidence(item, evidence)
        total += weight
        if result.matched:
            earned += weight
            matched.append({"kind": kind, "requirement": item, "evidence": result.reason})
            justifications.append(f"{item}: atendido por {result.reason}")
        else:
            gaps.append({"kind": kind, "requirement": item})
            justifications.append(f"{item}: sem evidência do perfil")
    return {
        "coverage": round(earned / total, 4) if total else 0.0,
        "matched": matched,
        "gaps": gaps,
        "justifications": justifications,
        "partial_description": partial,
        "message": "comparação incompleta" if partial else requirements.message,
        "score_label": "Cobertura de evidências",
    }
