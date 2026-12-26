from __future__ import annotations

from uuid import uuid4

from docx import Document
from fastapi.testclient import TestClient

from api.main import app
from infra.sources.base import JobSearchQuery, JobSourceResult
from services import job_search

client = TestClient(app, base_url="http://localhost")


class FakeSource:
    name = "tavily"

    def __init__(self, result: JobSourceResult):
        self.result = result

    def configured(self) -> bool:
        return True

    def search(self, query: JobSearchQuery) -> list[JobSourceResult]:
        return [self.result]


def test_full_flow_import_discover_generate_approve(tmp_path) -> None:
    workspace_id = f"ws-{uuid4().hex[:8]}"
    resume = tmp_path / "resume.docx"
    doc = Document()
    doc.add_paragraph("Jane Doe")
    doc.add_paragraph("jane@example.com")
    doc.add_paragraph("Summary")
    doc.add_paragraph("Backend engineer")
    doc.add_paragraph("Skills")
    doc.add_paragraph("Python, FastAPI")
    doc.add_paragraph("Experience")
    doc.add_paragraph("Backend Developer at Acme")
    doc.save(resume)

    imported = client.post(
        "/api/profiles/import",
        params={"workspace_id": workspace_id},
        files={
            "file": (
                "resume.docx",
                resume.read_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert imported.status_code == 200
    profile_id = imported.json()["profile"]["id"]
    assert imported.json()["persisted"] is True

    confirmed = client.post(
        f"/api/profiles/{profile_id}/confirm",
        params={"workspace_id": workspace_id},
    )
    assert confirmed.status_code == 200

    def fake_build_sources(settings, selected=None):
        return [
            FakeSource(
                JobSourceResult(
                    source="tavily",
                    source_url="https://example.com/full-flow",
                    title="Python Dev",
                    company="Acme",
                    location="Remote",
                    description="Need Python and FastAPI",
                    posted_at="2026-12-01T00:00:00+00:00",
                )
            )
        ]

    original_build_sources = job_search._build_sources
    job_search._build_sources = fake_build_sources
    try:
        discovered = client.post(
            "/api/jobs/discover",
            json={"role": "Python Dev", "workspace_id": workspace_id, "limit": 5},
        )
    finally:
        job_search._build_sources = original_build_sources
    assert discovered.status_code == 200
    discovered_job = discovered.json()["jobs"][0]
    job_id = discovered_job["id"]
    assert discovered_job["published_at"] == "2026-12-01T00:00:00+00:00"

    draft = client.post(
        "/api/drafts/generate",
        json={
            "profile_id": profile_id,
            "job_id": job_id,
            "workspace_id": workspace_id,
        },
    )
    assert draft.status_code == 200
    assert draft.json()["validation"]["ok"] is True
    assert draft.json()["job_id"] == job_id
    assert draft.json()["job_url"] == "https://example.com/full-flow"
    assert draft.json()["published_at"] == "2026-12-01T00:00:00+00:00"
    draft_id = draft.json()["draft_id"]

    validated = client.post(
        "/api/drafts/validate",
        json={"draft_id": draft_id, "workspace_id": workspace_id},
    )
    assert validated.status_code == 200

    approved = client.post(
        "/api/applications/approve",
        json={"draft_id": draft_id, "workspace_id": workspace_id},
    )
    assert approved.status_code == 200
    assert approved.json()["job_id"] == job_id
    assert approved.json()["job_url"] == "https://example.com/full-flow"
    assert approved.json()["published_at"] == "2026-12-01T00:00:00+00:00"
    exports = approved.json()["exports"]
    assert {item["format"] for item in exports} == {"md", "pdf", "docx"}
    assert approved.json()["profile_id"] == profile_id

    for fmt in ("pdf", "docx"):
        preview = client.get(
            f"/api/exports/{draft_id}/preview",
            params={"fmt": fmt, "workspace_id": workspace_id},
        )
        assert preview.status_code == 200
        if fmt == "pdf":
            assert preview.headers["content-type"] == "application/pdf"
            assert preview.content.startswith(b"%PDF")
            download = client.get(
                f"/api/exports/{draft_id}/download",
                params={"fmt": fmt, "workspace_id": workspace_id},
            )
            assert preview.content == download.content
        else:
            assert preview.headers["content-type"].startswith("image/png")
            assert preview.content.startswith(b"\x89PNG")

    md_preview = client.get(
        f"/api/exports/{draft_id}/preview",
        params={"fmt": "md", "workspace_id": workspace_id},
    )
    assert md_preview.status_code == 200
    assert "#" in md_preview.text

    for fmt in ("pdf", "docx", "md"):
        download = client.get(
            f"/api/exports/{draft_id}/download",
            params={"fmt": fmt, "workspace_id": workspace_id},
        )
        assert download.status_code == 200
        assert download.content
