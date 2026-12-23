import os

import pytest

from infra.db.session import check_database


@pytest.mark.integration
def test_database_connection_and_pgvector() -> None:
    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL not set")
    assert check_database(url) is True


@pytest.mark.integration
def test_legacy_job_backfill(monkeypatch) -> None:
    from uuid import uuid4

    from sqlalchemy import text

    from infra.db.migrations import init_db as migration

    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL not set")
    engine = migration.get_engine(url)
    schema = "legacy_" + uuid4().hex
    with engine.connect() as conn:
        conn.execute(text(f"CREATE SCHEMA {schema}"))
        conn.execute(text(f"SET LOCAL search_path TO {schema}, public"))
        conn.execute(text("CREATE TABLE jobs (id text PRIMARY KEY, raw_metadata_json json)"))
        conn.execute(text("CREATE TABLE profiles (payload_json json)"))
        conn.execute(text("INSERT INTO profiles VALUES ('{}')"))
        payload = {"contact": {"full_name": "Ana", "github": "https://github.com/example"},
                   "soft_skills": ["Comunicação"]}
        import json

        conn.execute(text("INSERT INTO profiles VALUES (CAST(:p AS json))"),
                     {"p": json.dumps(payload)})
        conn.execute(
            text("INSERT INTO jobs VALUES (:id, json_build_object('posted_at', CAST(:v AS text)))"),
            [{"id": "a", "v": "2026-01-01T00:00:00Z"}, {"id": "b", "v": "unknown"}],
        )
        monkeypatch.setattr(migration, "get_engine", lambda _: conn.engine)
        # Bind both migration runs to the same rollback-only transaction.
        from contextlib import nullcontext

        monkeypatch.setattr(engine, "begin", lambda: nullcontext(conn))
        migration.init_db(url)
        assert conn.scalar(text("SELECT published_at IS NOT NULL FROM jobs WHERE id='a'"))
        conn.execute(
            text("UPDATE jobs SET publisher='board', published_at='2025-01-01' WHERE id='a'")
        )
        migration.init_db(url)
        rows = conn.execute(
            text(
                "SELECT publisher, published_at, date_precision, apply_url, analysis_json "
                "FROM jobs ORDER BY id"
            )
        ).all()
        assert rows[0][0] == "board" and rows[0][1].year == 2025
        assert tuple(rows[1]) == (None,) * 5
        assert conn.scalar(text("SELECT payload_json FROM profiles WHERE github IS NULL")) == {}
        migrated = conn.execute(text(
            "SELECT payload_json, github, soft_skills FROM profiles WHERE github IS NOT NULL"
        )).one()
        assert tuple(migrated) == (payload, payload["contact"]["github"], ["Comunicação"])
