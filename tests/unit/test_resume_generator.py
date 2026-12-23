from datetime import UTC, datetime

from domain.enums import EvidenceSourceType
from domain.models import CandidateEvidence, CandidateProfile, Contact, Experience, Job
from services.job_analyzer import JobAnalysis
from services.resume_generator import generate_resume_draft
from services.skill_loader import load_skill


class FakeLLM:
    def __init__(self, payload):
        self.payload = payload

    def generate_structured(self, *, prompt: str, schema: dict) -> dict:
        return self.payload


class CapturingLLM(FakeLLM):
    def __init__(self, payload):
        super().__init__(payload)
        self.prompts: list[str] = []

    def generate_structured(self, *, prompt: str, schema: dict) -> dict:
        self.prompts.append(prompt)
        return self.payload


def _profile() -> CandidateProfile:
    return CandidateProfile(
        id="p1",
        workspace_id="ws1",
        version=1,
        confirmed=True,
        contact=Contact(full_name="Jane"),
        summary="Backend dev",
        experiences=[Experience(company="Acme", role="Python Dev", achievements=["Built APIs"])],
        skills=["Python", "FastAPI"],
    )


def _job() -> Job:
    return Job(
        id="j1",
        workspace_id="ws1",
        source="tavily",
        source_url="https://example.com/job",
        collected_at=datetime(2026, 1, 1, tzinfo=UTC),
        title="Backend Engineer",
        company="Acme",
        requirements=["Python", "Kubernetes"],
        dedupe_key="dk",
        raw_metadata={},
    )


def _analysis() -> JobAnalysis:
    return JobAnalysis(
        role="Backend Engineer",
        company="Acme",
        seniority=None,
        responsibilities=["Build APIs"],
        required_skills=["Python", "Kubernetes"],
        nice_to_have=[],
    )


def _evidence() -> list[CandidateEvidence]:
    return [
        CandidateEvidence(
            id="e1",
            workspace_id="ws1",
            profile_version=1,
            claim="Built APIs with Python and FastAPI at Acme",
            source_type=EvidenceSourceType.RESUME,
            source_ref="resume.pdf#exp1",
            verified=True,
        )
    ]


def test_generator_keeps_evidence_and_moves_unproven_to_gaps() -> None:
    llm = FakeLLM(
        {
            "content": {
                "target_role": "Backend Engineer",
                "summary": "Python dev",
                "experiences": [
                    {
                        "company": "Acme",
                        "role": "Python Dev",
                        "achievements": ["Built APIs"],
                    },
                    {"company": "FakeCorp", "role": "CTO", "achievements": ["Invented"]},
                ],
                "skills": ["Python", "Kubernetes", "Go"],
            }
        }
    )
    draft = generate_resume_draft(
        profile=_profile(),
        job=_job(),
        analysis=_analysis(),
        evidence=_evidence(),
        skill=load_skill("skills/career_resume_optimizer/SKILL.md"),
        llm=llm,
    )
    assert draft.evidence_refs == ["e1"]
    assert "Python" in draft.content.skills
    assert "Kubernetes" not in draft.content.skills
    assert any("Kubernetes" in g or "skill_without_evidence:Kubernetes" in g for g in draft.gaps)
    assert all(exp.company != "FakeCorp" for exp in draft.content.experiences)
    assert any("experience_without_evidence" in g for g in draft.gaps)


def test_generator_sends_compact_prompt_to_llm() -> None:
    llm = CapturingLLM({"content": {"target_role": "Backend", "skills": ["Python"]}})
    generate_resume_draft(
        profile=_profile(),
        job=_job(),
        analysis=_analysis(),
        evidence=_evidence(),
        skill=load_skill("skills/career_resume_optimizer/SKILL.md"),
        llm=llm,
    )
    assert len(llm.prompts[0]) < 12000
    assert "…" in llm.prompts[0]


def test_generator_does_not_mutate_profile() -> None:
    profile = _profile()
    before = profile.model_dump()
    llm = FakeLLM({"content": {"target_role": "Backend", "summary": "x", "skills": ["Python"]}})
    generate_resume_draft(
        profile=profile,
        job=_job(),
        analysis=_analysis(),
        evidence=_evidence(),
        skill=load_skill("skills/career_resume_optimizer/SKILL.md"),
        llm=llm,
    )
    assert profile.model_dump() == before


def test_profile_extraction_and_grounded_generation() -> None:
    import json

    from domain.models import Project
    from services.profile_extractor import extract_profile

    profile = extract_profile(
        profile_id="p", workspace_id="ws1",
        text="Example\nhttps://github.com/example\nHabilidades técnicas: Python\n"
             "Habilidades interpessoais (Soft Skills): Comunicação, Empatia",
    )
    assert profile.contact.github == "https://github.com/example"
    assert profile.skills == ["Python"]
    assert profile.soft_skills == ["Comunicação", "Empatia"]
    profile.confirmed = True
    profile.projects = [Project(name=str(i)) for i in range(4)]
    profile.contact.email = "ana@example.org"
    profile.contact.phone = "11999990000"
    profile.contact.linkedin = "https://linkedin.com/in/example"
    llm = CapturingLLM({"skills": ["Python", "Empatia"], "soft_skills": ["Invented"],
                        "github": "fake", "phone": "fake", "projects": [{"name": "fake"}]})
    draft = generate_resume_draft(
        profile=profile, job=_job(), analysis=_analysis(), evidence=_evidence(),
        skill=load_skill("skills/career_resume_optimizer/SKILL.md"), llm=llm,
    )
    sent = json.loads(llm.prompts[0])["profile"]
    assert [project["name"] for project in sent["projects"]] == ["0", "1", "2", "3"]
    assert sent["github"] == draft.content.github == profile.contact.github
    assert draft.content.phone == "11999990000" and draft.content.full_name == "Example"
    assert draft.content.email == "ana@example.org"
    assert draft.content.linkedin == "https://linkedin.com/in/example"
    assert draft.content.soft_skills == profile.soft_skills
    assert draft.content.skills == ["Python"]
    assert not draft.content.projects


def test_repository_is_not_contact() -> None:
    from services.profile_extractor import extract_profile

    profile = extract_profile(profile_id="p", workspace_id="w",
                              text="Projects\nhttps://github.com/example/repo")
    assert profile.contact.github is None


def test_generation_reuses_analysis_after_invalid_provider_schema(monkeypatch) -> None:
    from unittest.mock import MagicMock

    from services import draft_flow, job_analysis_store

    job = _job()
    job.description = "Requisitos: Python"
    provider = CapturingLLM({"role": []})
    monkeypatch.setattr(job_analysis_store, "build_llm", lambda **kw: provider)
    monkeypatch.setattr(draft_flow, "_ensure_job", lambda *args, **kw: job)
    monkeypatch.setattr(draft_flow, "_ensure_profile", lambda *args, **kw: _profile())
    monkeypatch.setattr(draft_flow, "_collect_evidence", lambda *args, **kw: _evidence())
    monkeypatch.setattr(draft_flow, "JobRepository", MagicMock())
    monkeypatch.setattr(draft_flow, "DraftRepository", MagicMock())
    monkeypatch.setattr(draft_flow, "AuditRepository", MagicMock())
    monkeypatch.setattr(draft_flow, "audit_skill_execution", MagicMock())
    for _ in range(2):
        result = draft_flow.generate_and_store_draft(
            MagicMock(), workspace_id="ws1", profile_id="p", job_id=job.id
        )
        assert result.analysis["required_skills"] == ["Python"]
    assert len(provider.prompts) == 1
