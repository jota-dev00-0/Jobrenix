"""Explicit offline copy. The source connection uses a read-only transaction."""

import argparse
import json

from sqlalchemy import create_engine, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import make_url

from .models import Job
from .repository import JobRepository, jobs


def migrate_legacy(source_url: str, destination_url: str) -> dict[str, int]:
    source = make_url(source_url)
    destination = make_url(destination_url)
    if (source.host, source.port, source.database) == (
        destination.host,
        destination.port,
        destination.database,
    ):
        raise ValueError("Source and destination must be separate databases")
    if source.get_backend_name() != "postgresql" or destination.get_backend_name() != "postgresql":
        raise ValueError("Migration requires PostgreSQL")
    source_engine = create_engine(source_url)
    repository = JobRepository(destination_url)
    try:
        repository.initialize()
        with source_engine.begin() as reader:
            reader.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
            records = reader.execute(text("SELECT * FROM jobs")).mappings().all()
            with repository.engine.begin() as writer:
                copied = 0
                for row in records:
                    payload = dict(row)
                    payload.pop("created_at", None)  # Legacy persistence bookkeeping.
                    for old, new in (
                        ("requirements_json", "requirements"),
                        ("raw_metadata_json", "raw_metadata"),
                    ):
                        payload[new] = payload.pop(old) or ({} if new == "raw_metadata" else [])
                    job = Job.model_validate(payload)
                    data = job.model_dump(mode="json")
                    existing = writer.scalar(
                        select(jobs.c.payload).where(
                            jobs.c.workspace_id == job.workspace_id,
                            jobs.c.id == job.id,
                        )
                    )
                    if existing is not None and existing != data:
                        raise ValueError(
                            "Destination contains a conflicting job. Copy rolled back."
                        )
                    if existing is None:
                        writer.execute(
                            insert(jobs).values(
                                workspace_id=job.workspace_id,
                                id=job.id,
                                payload=data,
                            )
                        )
                        copied += 1
                return {"source_count": len(records), "copied": copied, "verified": len(records)}
    finally:
        source_engine.dispose()
        repository.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Copy jobs preserving IDs and workspaces")
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--destination-url", required=True)
    args = parser.parse_args()
    print(json.dumps(migrate_legacy(args.source_url, args.destination_url)))


if __name__ == "__main__":
    main()
