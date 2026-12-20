from __future__ import annotations

from dataclasses import dataclass

from domain.models import Job, ToolExecution
from infra.sources.base import JobSearchQuery, JobSourceResult
from services.job_search import discover_jobs


class FakeRepo:
    def __init__(self) -> None:
        self.saved: list[Job] = []

    def upsert(self, job: Job) -> Job:
        self.saved.append(job)
        return job


class FakeToolRepo:
    def __init__(self) -> None:
        self.logged: list[ToolExecution] = []

    def log(self, execution: ToolExecution) -> ToolExecution:
        self.logged.append(execution)
        return execution


@dataclass
class FakeSource:
    name: str
    _configured: bool = True
    _results: list[JobSourceResult] | None = None
    _error: Exception | None = None

    def configured(self) -> bool:
        return self._configured

    def search(self, query: JobSearchQuery) -> list[JobSourceResult]:
        if self._error:
            raise self._error
        return list(self._results or [])


def test_discover_jobs_persists_and_reports_sources(monkeypatch) -> None:
    from services import job_search

    def fake_build_sources(settings, selected=None):
        return [
            FakeSource(
                name="serpapi",
                _results=[
                    JobSourceResult(
                        source="serpapi",
                        source_url="https://example.com/1",
                        title="Python Dev",
                        company="Acme",
                        location="Remote",
                        description="Detailed description",
                        posted_at="2026-12-01T00:00:00+00:00",
                    )
                ],
            ),
            FakeSource(name="jooble", _configured=False),
            FakeSource(name="radar_empregos", _error=RuntimeError("boom")),
        ]

    monkeypatch.setattr(job_search, "_build_sources", fake_build_sources)
    repo = FakeRepo()
    tool_repo = FakeToolRepo()

    out = discover_jobs(
        role="Python",
        location="Remote",
        technologies=["python"],
        workspace_id="ws1",
        job_repo=repo,
        tool_execution_repo=tool_repo,
    )

    assert out["total_found"] == 1
    assert out["total_persisted"] == 1
    statuses = {s["source"]: s["status"] for s in out["sources"]}
    assert statuses["serpapi"] == "success"
    assert statuses["jooble"] == "skipped"
    assert statuses["radar_empregos"] == "error"
    assert repo.saved[0].workspace_id == "ws1"
    assert len(tool_repo.logged) == 3
