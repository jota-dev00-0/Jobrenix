import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from api.main import app
from infra.db.session import get_engine, get_session


@pytest.fixture
def job_client(monkeypatch):
    url = os.environ["DATABASE_URL"]
    database = make_url(url).database or ""
    assert database.startswith("jobrenix_spec_") or database.endswith("_test")
    with get_engine(url).connect() as connection:
        transaction = connection.begin()

        def session():
            with Session(connection, join_transaction_mode="create_savepoint") as db:
                yield db

        monkeypatch.setitem(app.dependency_overrides, get_session, session)
        try:
            yield TestClient(app, base_url="http://localhost"), uuid4().hex
        finally:
            transaction.rollback()
