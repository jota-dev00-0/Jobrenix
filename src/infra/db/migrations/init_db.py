from __future__ import annotations

import argparse
import os

from sqlalchemy import text

from infra.db.models import Base
from infra.db.session import get_engine


def init_db(database_url: str | None = None) -> None:
    engine = get_engine(database_url)
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Initialize the AI Career Agent database schema.")
    parser.add_argument("--database-url", default=os.getenv("DATABASE_URL"))
    args = parser.parse_args(argv)
    init_db(args.database_url)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
