import os
from pathlib import Path

import pytest

from core.workspace import resolve_workspace
from domain.models import CandidateProfile
from infra.db.migrations.init_db import init_db
from infra.db.session import get_sessionmaker
from infra.repositories.profile_repo import ProfileRepository
from services.data_deletion import delete_workspace_data


@pytest.mark.integration
def test_delete_workspace_data_removes_db_and_files(tmp_path: Path) -> None:
    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL not set")
    init_db(url)
    ws = resolve_workspace(tmp_path / "ws")
    (ws.uploads_dir / "cv.pdf").write_bytes(b"%PDF-1.4 test")
    (ws.exports_dir / "out.md").write_text("hello")

    Session = get_sessionmaker(url)
    with Session() as session:
        repo = ProfileRepository(session)
        repo.save_confirmed_profile(CandidateProfile(id="pdel", workspace_id="ws-del"))
        delete_workspace_data(session=session, workspace=ws, workspace_id="ws-del")
        assert repo.get_latest(workspace_id="ws-del", profile_id="pdel") is None

    assert list(ws.uploads_dir.iterdir()) == []
    assert list(ws.exports_dir.iterdir()) == []


@pytest.mark.integration
def test_delete_workspace_data_is_idempotent(tmp_path: Path) -> None:
    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL not set")
    init_db(url)
    ws = resolve_workspace(tmp_path / "ws2")
    Session = get_sessionmaker(url)
    with Session() as session:
        delete_workspace_data(session=session, workspace=ws, workspace_id="missing")
        delete_workspace_data(session=session, workspace=ws, workspace_id="missing")
