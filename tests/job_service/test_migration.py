import os
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from job_service.migrate import migrate_legacy
from sqlalchemy import text


def test_legacy_job_migration(repository):
    from infra.db.migrations.init_db import init_db
    from infra.db.session import get_engine

    source_url = os.environ["DATABASE_URL"]
    destination_url = os.environ["JOB_SERVICE_DATABASE_URL"]
    init_db(source_url)
    engine = get_engine(source_url)
    identity = uuid4().hex
    workspace = uuid4().hex
    with engine.begin() as connection:
        connection.execute(text("DELETE FROM jobs"))
        connection.execute(
            text("""
            INSERT INTO jobs (id, workspace_id, source, source_url, collected_at,
              title, company, description, requirements_json, status, dedupe_key,
              raw_metadata_json, published_at, date_precision, created_at)
            VALUES (:id, :workspace, 'radar', 'https://example.org/legacy', :date,
              'Backend', 'Example', 'Python', '["Python"]', 'unverified', :id,
              '{"source":"legacy"}', :date, 'exact', :date)
        """),
            {"id": identity, "workspace": workspace, "date": datetime(2026, 1, 1, tzinfo=UTC)},
        )
    first = migrate_legacy(source_url, destination_url)
    second = migrate_legacy(source_url, destination_url)
    assert first == {"source_count": 1, "copied": 1, "verified": 1}
    assert second == {"source_count": 1, "copied": 0, "verified": 1}
    saved = repository.get(workspace_id=workspace, job_id=identity)
    assert saved.id == identity and saved.workspace_id == workspace
    assert saved.requirements == ["Python"] and saved.title == "Backend"
    assert saved.company == "Example" and saved.raw_metadata == {"source": "legacy"}
    assert saved.published_at == datetime(2026, 1, 1, tzinfo=UTC)
    assert repository.get(workspace_id="another", job_id=identity) is None
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM jobs")) == 1
    saved.description = "Changed after migration"
    repository.save(saved)
    with pytest.raises(ValueError, match="conflicting"):
        migrate_legacy(source_url, destination_url)
    assert repository.get(workspace_id=workspace, job_id=identity).description == saved.description


def test_migration_rejects_shared_database():
    with pytest.raises(ValueError, match="separate databases"):
        migrate_legacy(os.environ["DATABASE_URL"], os.environ["DATABASE_URL"])
