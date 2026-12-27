from io import BytesIO

import pytest
from docx import Document
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from api.main import app
from infra.db.models import EvidenceRecord, ProfileRecord
from infra.db.session import get_session


@pytest.fixture
def local_client(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKSPACE_ROOT", str(tmp_path / "workspace"))
    engine = create_engine(f"sqlite:///{tmp_path / 'security_test.db'}")
    for model in (ProfileRecord, EvidenceRecord):
        model.__table__.create(engine)
    sessions = sessionmaker(bind=engine)

    def test_session():
        with sessions() as session:
            yield session

    app.dependency_overrides[get_session] = test_session
    try:
        yield TestClient(app, base_url="http://localhost:8000")
    finally:
        app.dependency_overrides.pop(get_session, None)
        engine.dispose()


def test_rejects_cross_origin_simple_post_and_host(local_client):
    for origin in ("https://evil.example", "null", "http://localhost:9000"):
        response = local_client.post(
            "/api/profiles/import",
            data={"file_path": "/tmp/private.pdf"},
            headers={"Origin": origin},
        )
        assert response.status_code == 403
        assert "access-control-allow-origin" not in response.headers
    assert local_client.get("/", headers={"Host": "evil.example"}).status_code == 400
    assert local_client.post(
        "/api/profiles/import", headers={"Host": "evil.example"}
    ).status_code == 400
    assert local_client.get("/", headers={"Host": "127.0.0.1:8000"}).status_code == 200


def test_paths_cannot_be_imported(local_client, tmp_path):
    path = tmp_path / "private.docx"
    doc = Document()
    doc.add_paragraph("Private Person")
    doc.save(path)
    for kwargs in (
        {"json": {"file_path": str(path)}},
        {"json": {"path": str(path)}},
        {"data": {"file_path": str(path)}},
        {"params": {"file_path": str(path)}},
    ):
        response = local_client.post("/api/profiles/import", **kwargs)
        assert response.status_code == 422
        assert "Private Person" not in response.text


def test_profile_multipart_upload_persists(local_client):
    doc = Document()
    doc.add_paragraph("Jane Doe")
    doc.add_paragraph("jane@example.com")
    doc.add_paragraph("Skills")
    doc.add_paragraph("Python")
    buffer = BytesIO()
    doc.save(buffer)
    response = local_client.post(
        "/api/profiles/import",
        headers={"Origin": "http://localhost:8000"},
        files={"file": (
            "resume.docx", buffer.getvalue(),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )},
    )
    assert response.status_code == 200, response.text
    assert response.json()["persisted"] is True
    assert response.json()["profile"]["contact"]["full_name"] == "Jane Doe"
