from __future__ import annotations

from sqlalchemy import text

from infra.db.models import Base
from infra.db.session import get_engine


def init_db(database_url: str | None = None) -> None:
    engine = get_engine(database_url)
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)


if __name__ == "__main__":
    init_db()
