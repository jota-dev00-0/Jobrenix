from pathlib import Path

from domain.enums import EvidenceSourceType
from domain.models import CandidateEvidence, CandidateProfile
from services.matching import assess_match, load_matching_config


def test_load_matching_config_defaults_when_missing(tmp_path: Path) -> None:
    cfg = load_matching_config(tmp_path / "nope.yaml")
    assert cfg["weights"]["required_skill"] > 0


def test_matching_marks_gaps_and_matches() -> None:
    profile = CandidateProfile(
        id="p1",
        workspace_id="ws1",
        version=1,
        skills=["Python", "FastAPI"],
        experiences=[],
    )
    assessment = assess_match(
        assessment_id="a1",
        workspace_id="ws1",
        job_id="j1",
        profile=profile,
        evidences=[],
        required_items=["Python", "Kubernetes"],
        nice_to_have=["AWS"],
    )
    assert any("required:Python" in m for m in assessment.matched)
    assert any("required:Kubernetes" in g for g in assessment.gaps)
    assert any("not a hiring probability" in j.lower() for j in assessment.justifications)


def test_matching_uses_evidence_text() -> None:
    profile = CandidateProfile(id="p2", workspace_id="ws1", version=1)
    ev = CandidateEvidence(
        id="e1",
        workspace_id="ws1",
        profile_version=1,
        claim="Built APIs with Docker",
        source_type=EvidenceSourceType.PROJECT,
        source_ref="project:api",
        verified=True,
    )
    assessment = assess_match(
        assessment_id="a2",
        workspace_id="ws1",
        job_id="j2",
        profile=profile,
        evidences=[ev],
        required_items=["Docker"],
    )
    assert assessment.gaps == []
    assert assessment.score == 1.0
