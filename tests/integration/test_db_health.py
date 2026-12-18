import os

import pytest

from infra.db.session import check_database


@pytest.mark.integration
def test_database_connection_and_pgvector() -> None:
    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL not set")
    assert check_database(url) is True
