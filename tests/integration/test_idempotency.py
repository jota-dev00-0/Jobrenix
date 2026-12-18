import os
from datetime import UTC, datetime
from pathlib import Path

import pytest

from domain.enums import JobVerificationStatus
from domain.models import Job
from infra.db.migrations.init_db import init_db
from infra.db.session import get_sessionmaker
from infra.repositories.job_repo import JobRepository


@pytest.mark.integration
def test_job_re_reprocessing_does_not_duplicate(tmp_path: Path) -> None:
    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL not set")
    init_db(url)
    Session = get_sessionmaker(url)
    with Session() as session:
        repo = JobRepository(session)
        ws = "ws-reproc"
        base = Job(
            id="jr1",
            workspace_id=ws,
            source="tavily",
            source_url="https://example.com/job-r",
            collected_at=datetime(2026, 1, 1, tzinfo=UTC),
            title="Python Dev",
            company="Acme",
            status=JobVerificationStatus.UNVERIFIED,
            dedupe_key="dk-r",
            raw_metadata={"sources": ["tavily"]},
        )
        repo.upsert(base)
        again = base.model_copy(update={"id": "jr2"})
        repo.upsert(again)
        jobs = repo.list_jobs(workspace_id=ws)
        assert len(jobs) == 1
        assert jobs[0].raw_metadata["sources"] == ["tavily"]


@pytest.mark.integration
def test_merge_preserves_all_sources(tmp_path: Path) -> None:
    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL not set")
    init_db(url)
    Session = get_sessionmaker(url)
    with Session() as session:
        repo = JobRepository(session)
        ws = "ws-merge"
        j1 = Job(
            id="jm1",
            workspace_id=ws,
            source="tavily",
            source_url="https://example.com/job-m",
            collected_at=datetime(2026, 1, 1, tzinfo=UTC),
            title="Python Dev",
            company="Acme",
            status=JobVerificationStatus.UNVERIFIED,
            dedupe_key="dk-m",
            raw_metadata={"sources": ["tavily"]},
        )
        j2 = j1.model_copy(
            update={
                "id": "jm2",
                "source": "radar_empregos",
                "raw_metadata": {"sources": ["radar_empregos"]},
            }
        )
        repo.upsert(j1)
        repo.upsert(j2)
        jobs = repo.list_jobs(workspace_id=ws)
        assert len(jobs) == 1
        assert sorted(jobs[0].raw_metadata["sources"]) == [
            "radar_empregos",
            "tavily",
        ]


@pytest.mark.integration
def test_profile_reconfirm_does_not_overwrite_version(tmp_path: Path) -> None:
    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL not set")
    init_db(url)
    Session = get_sessionmaker(url)
    from domain.models import CandidateProfile
    from infra.repositories.profile_repo import ProfileRepository

    with Session() as session:
        repo = ProfileRepository(session)
        ws = "ws-prof"
        p = CandidateProfile(id="pp", workspace_id=ws, version=1, confirmed=True)
        repo.save_confirmed_profile(p)
        repo.save_confirmed_profile(p)
        repo.save_confirmed_profile(p)
        latest = repo.get_latest(workspace_id=ws, profile_id="pp")
        assert latest.version == 3
        assert len(repo.list_versions(workspace_id=ws, profile_id="pp")) == 3
