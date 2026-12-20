import os

import pytest
from sqlalchemy import text

from infra.db.migrations.init_db import init_db
from infra.db.session import get_engine


@pytest.fixture(autouse=True)
def clean_db():
    url = os.getenv("DATABASE_URL")
    if not url:
        yield
        return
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
        for table in table_names:
            conn.execute(text(f"TRUNCATE TABLE {table} RESTART IDENTITY CASCADE"))
    yield
