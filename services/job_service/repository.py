from sqlalchemy import JSON, Column, MetaData, String, Table, create_engine, select
from sqlalchemy.dialects.postgresql import insert

from .models import Job

metadata = MetaData()
jobs = Table(
    "service_jobs",
    metadata,
    Column("workspace_id", String, primary_key=True),
    Column("id", String, primary_key=True),
    Column("payload", JSON, nullable=False),
)


class JobRepository:
    def __init__(self, database_url: str):
        self.engine = create_engine(database_url, pool_pre_ping=True)

    def initialize(self) -> None:
        metadata.create_all(self.engine)

    def close(self) -> None:
        self.engine.dispose()

    def get(self, *, workspace_id: str, job_id: str) -> Job | None:
        with self.engine.connect() as connection:
            payload = connection.scalar(
                select(jobs.c.payload).where(
                    jobs.c.workspace_id == workspace_id,
                    jobs.c.id == job_id,
                )
            )
        return Job.model_validate(payload) if payload else None

    def save(self, job: Job) -> Job:
        statement = insert(jobs).values(
            workspace_id=job.workspace_id,
            id=job.id,
            payload=job.model_dump(mode="json"),
        )
        with self.engine.begin() as connection:
            connection.execute(
                statement.on_conflict_do_update(
                    index_elements=[jobs.c.workspace_id, jobs.c.id],
                    set_={"payload": statement.excluded.payload},
                )
            )
        return job

    def list_jobs(self, *, workspace_id: str) -> list[Job]:
        with self.engine.connect() as connection:
            rows = connection.scalars(
                select(jobs.c.payload).where(
                    jobs.c.workspace_id == workspace_id,
                )
            ).all()
        return sorted(
            (Job.model_validate(row) for row in rows),
            key=lambda job: (job.collected_at, job.id),
            reverse=True,
        )
