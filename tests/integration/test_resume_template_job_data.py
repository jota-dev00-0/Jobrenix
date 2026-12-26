import subprocess
from datetime import datetime
from pathlib import Path

import pytest
from docx import Document
from fastapi.testclient import TestClient
from pypdf import PdfReader

from api.main import app
from infra.llm.provider import MockLLMProvider
from infra.sources.base import JobSourceResult
from services import job_analysis_store, job_search
from services.exporters.service import export_approved_draft
from services.profile_import import extract_text
from tests.integration.test_db_health import test_legacy_job_backfill as legacy_migration
from tests.integration.test_full_flow import FakeSource
from tests.unit.test_exporters import pages, read_artifact, sample

client = TestClient(app, base_url="http://localhost")


def discover(monkeypatch, *, host="board.example", date=None, company="Acme", description=None):
    result = JobSourceResult(
        source="tavily",
        source_url=f"https://{host}/1",
        title="Dev",
        company=company,
        posted_at=date,
        description=description,
    )
    monkeypatch.setattr(job_search, "_build_sources", lambda *a, **kw: [FakeSource(result)])
    response = client.post("/api/jobs/discover", json={"role": "Dev"})
    assert response.status_code == 200
    return response.json()["jobs"][0]


def test_missing_company_not_inferred(monkeypatch):
    job = discover(monkeypatch, company=None, date="invalid")
    assert job["company"] is None and job["published_at"] is None
    assert "empresa não informada" in job["origin_phrase"]
    assert "data não informada" in job["origin_phrase"]


def test_job_card_origin_phrase(monkeypatch):
    discover(monkeypatch, date="2026-01-02")
    job = client.get("/api/jobs/list").json()["jobs"][0]
    expected = "Acme · publicada no board.example em 02/01/2026 · encontrada via Tavily"
    assert job["origin_phrase"] == expected
    for source, date, phrase in [
        ("serpapi", "há 3 dias", "publicada no Portal há cerca de 3 dias · encontrada via SerpAPI"),
        (
            "jooble",
            "2026-01-02",
            "publicada no Portal · atualizada em 02/01/2026 · "
            "encontrada via Jooble · descrição parcial",
        ),
        ("tavily", None, "publicada no jobs.example · data não informada · encontrada via Tavily"),
    ]:
        listing = JobSourceResult(
            source=source,
            title=source,
            company="Acme",
            source_url=f"https://jobs.example/{source}",
            posted_at=date,
            raw_metadata={
                "via": "Portal",
                "source_site": "Portal",
                "partial_description": source == "jooble",
            },
        )
        monkeypatch.setattr(
            job_search, "_build_sources", lambda *a, item=listing, **kw: [FakeSource(item)]
        )
        card = client.post("/api/jobs/discover", json={"role": "Dev"}).json()["jobs"][0]
        assert card["origin_phrase"] == "Acme · " + phrase


def test_search_keeps_saved_publication_date(monkeypatch):
    first = discover(monkeypatch, date="2026-01-02")
    assert datetime.fromisoformat(first["published_at"]).isoformat() == "2026-01-02T00:00:00+00:00"
    for date in ("", "invalid"):
        job = discover(monkeypatch, host="portal.example", date=date)
        assert job["id"] == first["id"]
        assert job["published_at"] == first["published_at"]
        assert job["raw_metadata"]["publishers"] == ["board.example", "portal.example"]
        assert len(job["raw_metadata"]["links"]) == 2


def test_no_proprietary_fonts_or_personal_resumes_committed():
    files = subprocess.check_output(["git", "ls-files", "-z"], text=True).split("\0")
    for name in files:
        path = Path(name)
        assert "captures" not in path.parts
        if path.suffix.lower() in {".docx", ".pdf", ".ttf", ".otf", ".woff", ".woff2"}:
            assert name == "src/services/exporters/templates/LibreFranklin.ttf"


def test_analysis_round_trip(monkeypatch):
    provider = MockLLMProvider({"role": []})
    monkeypatch.setattr(job_analysis_store, "build_llm", lambda **kw: provider)
    job = discover(monkeypatch, description="Responsabilidades:\nCriar APIs\nRequisitos: Python")
    url = "/api/jobs/analyze?job_id=" + job["id"]
    for _ in range(2):
        analysis = client.post(url).json()["analysis"]
        assert analysis["responsibilities"] == ["Criar APIs"]
        assert analysis["required_skills"] == ["Python"]
    assert len(provider.prompts) == 1
    assert client.get("/api/jobs/list").json()["jobs"][0]["requirements"] == ["Python"]
    discover(monkeypatch, description="Dev")
    analysis = client.post(url).json()["analysis"]
    assert not analysis["available"] and analysis["message"] == "análise indisponível"
    assert not analysis["required_skills"] and len(provider.prompts) == 2


@pytest.mark.parametrize("count", [0, 3, 6])
@pytest.mark.parametrize("experience", [True, False])
def test_approved_formats(tmp_path, count, experience, monkeypatch):
    from api import routes_exports

    source = tmp_path / "input.docx"
    doc = Document()
    doc.add_paragraph("Proﬁssional")
    doc.save(source)
    draft = sample(count)
    draft.content.summary = extract_text(source) + " " + draft.content.summary
    if not experience:
        draft.content.experiences = []
    artifacts = export_approved_draft(workspace_id="ws1", draft=draft, base_dir=tmp_path)
    assert {a.format for a in artifacts} == {"pdf", "docx", "md"}
    for artifact in artifacts:
        path = Path(artifact.path)
        body = read_artifact(artifact).lower()
        for word in (
            "profissional",
            "pessoa exemplo",
            "dev@example.org",
            "instituto virtual",
            "cloud básico",
            "português",
            "comunicação",
            "łódź",
            "ж",
        ):
            assert word in " ".join(body.split())
        assert not any(word in body for word in ("gaps", "keywords", "?"))
        assert ("projetos" in body) == bool(count)
        for i in range(count):
            assert f"projeto{i}" in body
        if artifact.format == "pdf":
            pdf = PdfReader(path)
            assert len(pdf.pages) <= 2 and round(pdf.pages[0].mediabox.width) == 595
            data = pdf.pages[0].get_contents().get_data()
            assert b"0.9843 0.9725 0.9529 rg" in data and b" re f" in data
            if experience or count:
                assert data.count(b" l S") >= 3
            assert ("experiência" in body) == experience
            monkeypatch.setattr(routes_exports, "_export_path", lambda *a, path=path, **kw: path)
            response = client.get("/api/exports/preview/preview?fmt=pdf")
            assert response.content == path.read_bytes()
        elif artifact.format == "docx":
            doc = Document(path)
            assert doc.styles["Normal"].font.name == "Arial"
            assert round(doc.sections[0].page_height.cm, 1) == 29.7
            assert len(pages(path)) <= 2


def test_migrate_twice_with_existing_rows(monkeypatch):
    legacy_migration(monkeypatch)


@pytest.mark.parametrize("count", [3, 6])
def test_no_provider_projects_through_approval(tmp_path, monkeypatch, count):
    from types import SimpleNamespace

    from infra.embeddings.provider import LocalHashEmbeddingProvider
    from services import draft_flow

    monkeypatch.setenv("LLM_PROVIDER", "mock")
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setattr(draft_flow, "build_embedding_provider", LocalHashEmbeddingProvider)
    doc = Document()
    for line in [
        "Pessoa Exemplo",
        "demo@example.org",
        "Resumo",
        "Proﬁssional de software",
        "Skills",
        "Python",
        "Projetos",
    ]:
        doc.add_paragraph(line)
    names = [f"Aplicativo{i}" for i in range(count)]
    for name in names:
        doc.add_paragraph(name)
        doc.add_paragraph(f"https://github.com/example/{name}")
    path = tmp_path / "input.docx"
    doc.save(path)
    imported = client.post(
        "/api/profiles/import",
        files={
            "file": (
                "input.docx",
                path.read_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    ).json()
    profile = imported["profile"]
    assert [p["name"] for p in profile["projects"]] == names
    assert "Profissional" in profile["summary"]
    pid = profile["id"]
    assert client.post(f"/api/profiles/{pid}/confirm").status_code == 200
    job = discover(monkeypatch, description="Requisitos: Python")
    draft = client.post(
        "/api/drafts/generate", json={"profile_id": pid, "job_id": job["id"]}
    ).json()
    assert [p["name"] for p in draft["draft"]["content"]["projects"]] == names
    did = draft["draft_id"]
    approved = client.post("/api/applications/approve", json={"draft_id": did})
    assert approved.status_code == 200, approved.text
    for fmt in ("md", "docx", "pdf"):
        response = client.get(f"/api/exports/{did}/download?fmt={fmt}")
        assert response.status_code == 200
        path = tmp_path / f"out.{fmt}"
        path.write_bytes(response.content)
        body = read_artifact(SimpleNamespace(format=fmt, path=path))
        for name in names:
            assert name in body


def test_adapter_evidence_survives_discovery(monkeypatch):
    import httpx

    from infra.sources.jooble import JoobleSource
    from infra.sources.serpapi import SerpApiJobsSource

    listing = {
        "title": "Dev",
        "link": "https://board.example/1",
        "job_highlights": [{"title": "Qualifications", "items": ["Python"]}],
    }
    snippet = {"title": "Analyst", "link": "https://portal.example/1", "snippet": "Trecho"}
    serp = SerpApiJobsSource(
        api_key="test",
        transport=httpx.MockTransport(
            lambda _: httpx.Response(200, json={"jobs_results": [listing]})
        ),
    )
    jooble = JoobleSource(
        api_key="test",
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"jobs": [snippet]})),
    )
    monkeypatch.setattr(job_search, "_build_sources", lambda *a, **kw: [serp, jooble])
    response = client.post("/api/jobs/discover", json={"role": "Dev"})
    assert response.json()["total_persisted"] == 2
    jobs = {job["source"]: job for job in client.get("/api/jobs/list").json()["jobs"]}
    assert jobs["serpapi"]["requirements"] == ["Python"]
    assert jobs["jooble"]["raw_metadata"]["partial_description"]
    assert jobs["jooble"]["requirements"] == []
