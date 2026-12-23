from __future__ import annotations

import argparse
import os
from datetime import UTC, datetime

from sqlalchemy import inspect, text

from infra.db.models import Base
from infra.db.session import get_engine


def init_db(database_url: str | None = None) -> None:
    engine = get_engine(database_url)
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)
    with engine.begin() as conn:
        # Keep historical versions and future writes derived from the same profile payload.
        conn.execute(text("""
            ALTER TABLE profiles
              ADD COLUMN IF NOT EXISTS github TEXT GENERATED ALWAYS AS
                (payload_json->'contact'->>'github') STORED,
              ADD COLUMN IF NOT EXISTS soft_skills JSON GENERATED ALWAYS AS
                (payload_json->'soft_skills') STORED
        """))
        legacy = "published_at" not in {c["name"] for c in inspect(conn).get_columns("jobs")}
        conn.execute(
            text("""
            ALTER TABLE jobs
                ADD COLUMN IF NOT EXISTS publisher TEXT,
                ADD COLUMN IF NOT EXISTS published_at TIMESTAMPTZ,
                ADD COLUMN IF NOT EXISTS date_precision TEXT,
                ADD COLUMN IF NOT EXISTS apply_url TEXT,
                ADD COLUMN IF NOT EXISTS analysis_json JSON
        """)
        )
        if legacy:
            rows = conn.execute(
                text("""
                SELECT id, raw_metadata_json->>'posted_at' FROM jobs
                WHERE published_at IS NULL AND raw_metadata_json->>'posted_at' IS NOT NULL
            """)
            )
            for job_id, value in rows:
                try:
                    posted = datetime.fromisoformat(value.strip())
                except ValueError:
                    continue
                if posted.tzinfo is None:
                    posted = posted.replace(tzinfo=UTC)
                conn.execute(
                    text(
                        "UPDATE jobs SET published_at=:posted WHERE id=:id AND published_at IS NULL"
                    ),
                    {"posted": posted, "id": job_id},
                )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Initialize the Jobrenix database schema.")
    parser.add_argument("--database-url", default=os.getenv("DATABASE_URL"))
    args = parser.parse_args(argv)
    init_db(args.database_url)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
