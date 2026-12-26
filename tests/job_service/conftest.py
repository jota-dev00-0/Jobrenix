import os

import pytest
from job_service.repository import JobRepository
from sqlalchemy import text
from sqlalchemy.engine import make_url


@pytest.fixture
def repository():
    url = os.environ["JOB_SERVICE_DATABASE_URL"]
    name = make_url(url).database
    assert name and name.startswith("jobrenix_spec_")
    source_name = make_url(os.environ["DATABASE_URL"]).database
    assert source_name and source_name.startswith("jobrenix_spec_")
    assert name != source_name
    repo = JobRepository(url)
    repo.initialize()
    with repo.engine.begin() as connection:
        assert connection.scalar(text("SELECT current_database()")) == name
        connection.execute(text("DELETE FROM service_jobs"))
    yield repo
    repo.close()
