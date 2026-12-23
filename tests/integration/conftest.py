import os

import pytest
from sqlalchemy import text
from sqlalchemy.engine import make_url

from infra.db.migrations.init_db import init_db
from infra.db.session import get_engine


@pytest.fixture(autouse=True)
def clean_db():
    url = os.getenv("DATABASE_URL")
    if not url:
        yield
        return
    database = make_url(url).database or ""
    if not (database.endswith("_test") or database.startswith("jobrenix_spec_")):
        pytest.fail("Limpeza bloqueada. Use DATABASE_URL com um banco exclusivo de teste (*_test).")
    init_db(url)
    engine = get_engine(url)
    table_names = [
        "evidence_embeddings",
        "evidences",
        "profiles",
        "jobs",
        "drafts",
        "exports",
        "applications",
        "tool_executions",
        "skill_executions",
        "audit_records",
    ]
    with engine.begin() as conn:
        if conn.scalar(text("SELECT current_database()")) != database:
            pytest.fail("Banco conectado diferente do banco de teste. Limpeza bloqueada.")
        for table in table_names:
            conn.execute(text(f"TRUNCATE TABLE {table} RESTART IDENTITY CASCADE"))
    yield
