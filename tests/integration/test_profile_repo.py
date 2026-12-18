import os

import pytest

from domain.enums import EvidenceSourceType
from domain.models import CandidateEvidence, CandidateProfile
from infra.db.migrations.init_db import init_db
from infra.db.session import get_sessionmaker
from infra.repositories.profile_repo import ProfileRepository


@pytest.mark.integration
def test_profile_versions_and_evidence_are_persisted() -> None:
    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL not set")
    init_db(url)
    Session = get_sessionmaker(url)
    with Session() as session:
        repo = ProfileRepository(session)
        ws = "ws-ver-isolated"
        profile_id = "pver-isolated"
        p1 = CandidateProfile(id=profile_id, workspace_id=ws)
        v1 = repo.save_confirmed_profile(p1)
        v2 = repo.save_confirmed_profile(p1.model_copy(update={"summary": "updated"}))
        assert v1.version == 1
        assert v2.version == 2
        versions = repo.list_versions(workspace_id=ws, profile_id=profile_id)
        assert [v.version for v in versions] == [1, 2]

        ev = CandidateEvidence(
            id="e-ver-1",
            workspace_id=ws,
            profile_version=2,
            claim="Knows Python",
            source_type=EvidenceSourceType.RESUME,
            source_ref="resume.pdf#skills",
            verified=True,
        )
        repo.save_evidence(ev)
        evs = repo.list_evidence(workspace_id=ws, profile_version=2)
        assert any(e.claim == "Knows Python" for e in evs)


@pytest.mark.integration
def test_profile_repo_is_workspace_scoped() -> None:
    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL not set")
    init_db(url)
    Session = get_sessionmaker(url)
    with Session() as session:
        repo = ProfileRepository(session)
        repo.save_confirmed_profile(CandidateProfile(id="pX", workspace_id="wsA"))
        repo.save_confirmed_profile(CandidateProfile(id="pX", workspace_id="wsB"))
        assert repo.get_latest(workspace_id="wsA", profile_id="pX").workspace_id == "wsA"
        assert repo.get_latest(workspace_id="wsB", profile_id="pX").workspace_id == "wsB"
