import os

import pytest

from infra.db.migrations.init_db import init_db
from infra.db.session import get_sessionmaker
from infra.repositories.audit_repo import AuditRepository


@pytest.mark.integration
def test_audit_repo_persists_sanitized_record() -> None:
    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL not set")
    init_db(url)
    Session = get_sessionmaker(url)
    with Session() as session:
        repo = AuditRepository(session)
        record = repo.log(
            workspace_id="ws1",
            actor="local-user",
            action="profile_confirmed",
            entity_type="candidate_profile",
            entity_id="p1",
            version="1",
            metadata={"source": "ui"},
        )
        assert record.id is not None
        rows = repo.list_by_workspace("ws1")
        assert any(r.action == "profile_confirmed" for r in rows)


@pytest.mark.integration
def test_audit_repo_rejects_sensitive_metadata() -> None:
    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL not set")
    init_db(url)
    Session = get_sessionmaker(url)
    with Session() as session:
        repo = AuditRepository(session)
        with pytest.raises(ValueError):
            repo.log(
                workspace_id="ws1",
                actor="local-user",
                action="export",
                entity_type="draft",
                metadata={"token": "secret"},
            )
