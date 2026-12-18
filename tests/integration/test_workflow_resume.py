import os
from datetime import UTC, datetime

from domain.enums import EvidenceSourceType, JobVerificationStatus
from domain.models import CandidateEvidence, CandidateProfile, Contact, Experience, Job
from infra.db.migrations.init_db import init_db
from infra.db.session import get_sessionmaker
from infra.repositories.job_repo import JobRepository
from infra.repositories.profile_repo import ProfileRepository
from services.skill_loader import load_skill
from workflow.graph import run_resume_workflow


class FakeLLM:
    def generate_structured(self, *, prompt: str, schema: dict) -> dict:
        props = schema.get("properties", {})
        # job analysis schema
        if "required_skills" in props and "responsibilities" in props:
            return {
                "role": "Python Dev",
                "company": "Acme",
                "location": None,
                "seniority": None,
                "responsibilities": ["Build APIs"],
                "required_skills": ["Python", "FastAPI"],
                "nice_to_have": [],
            }
        # resume content schema
        return {
            "target_role": "Python Dev",
            "summary": "Python dev with FastAPI experience",
            "experiences": [
                {"company": "Acme", "role": "Python Dev", "achievements": ["Built APIs"]}
            ],
            "projects": [],
            "skills": ["Python", "FastAPI"],
            "education": [],
            "certifications": [],
            "languages": [],
            "keywords": ["Python", "FastAPI"],
        }


def _profile() -> CandidateProfile:
    return CandidateProfile(
        id="p1",
        workspace_id="ws-flow",
        version=1,
        confirmed=True,
        contact=Contact(full_name="Jane"),
        summary="Backend Python",
        experiences=[Experience(company="Acme", role="Python Dev", achievements=["Built APIs"])],
        skills=["Python", "FastAPI"],
    )


def _job() -> Job:
    return Job(
        id="j1",
        workspace_id="ws-flow",
        source="tavily",
        source_url="https://example.com/job/1",
        collected_at=datetime(2026, 1, 1, tzinfo=UTC),
        title="Python Dev",
        company="Acme",
        description="Need Python and FastAPI",
        requirements=["Python", "FastAPI"],
        status=JobVerificationStatus.ACTIVE,
        dedupe_key="dk-flow-1",
        raw_metadata={"sources": ["tavily"]},
    )


def test_workflow_resume_is_idempotent(tmp_path) -> None:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL required for integration test")
    init_db(url)
    Session = get_sessionmaker(url)
    with Session() as session:
        ProfileRepository(session).save_confirmed_profile(_profile())
        JobRepository(session).upsert(_job())
        session.commit()

    llm = FakeLLM()
    skill = load_skill("skills/career_resume_optimizer/SKILL.md")
    run_id = "run-fixed-1"
    evidence = [
        CandidateEvidence(
            id="e-flow-1",
            workspace_id="ws-flow",
            profile_version=1,
            claim="Built APIs with Python and FastAPI at Acme",
            source_type=EvidenceSourceType.RESUME,
            source_ref="resume.pdf#1",
            verified=True,
        )
    ]

    with Session() as session:
        first = run_resume_workflow(
            session=session,
            run_id=run_id,
            workspace_id="ws-flow",
            profile=_profile(),
            job=_job(),
            evidence=evidence,
            llm=llm,
            skill=skill,
            base_dir=tmp_path,
            interrupt_after="validate",
        )
        session.commit()

    with Session() as session:
        resumed = run_resume_workflow(
            session=session,
            run_id=run_id,
            workspace_id="ws-flow",
            profile=_profile(),
            job=_job(),
            evidence=evidence,
            llm=llm,
            skill=skill,
            base_dir=tmp_path,
        )
        session.commit()

    assert first["draft_id"] == resumed["draft_id"]
    assert len(resumed["export_paths"]) == 3
    assert len(set(resumed["export_paths"])) == 3
    from pathlib import Path

    files = list((Path(tmp_path) / "ws-flow" / "documents").glob("*"))
    assert len(files) == 3
