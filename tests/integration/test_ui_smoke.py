from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app, base_url="http://localhost")


def test_index_served() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "Jobrenix" in response.text
    assert response.headers["cache-control"] == "no-store"


def test_ui_assets_served() -> None:
    for asset in ("/ui/app.js", "/ui/styles.css"):
        response = client.get(asset)
        assert response.status_code == 200
        assert response.text
        assert response.headers["cache-control"] == "no-store"


def test_search_form_uses_selectors_and_default_limit() -> None:
    html = client.get("/").text
    for expected in (
        '<select name="seniority">',
        '<select name="work_model">',
        '<select name="sources">',
        '<option value="auxiliar">',
        '<option value="estagiario">',
        '<option value="trainee">',
        '<option value="serpapi">',
        '<option value="jooble">',
        '<option value="radar_empregos">',
        '<option value="tavily">',
        'type="number" min="1" max="50" value="15"',
    ):
        assert expected in html
    for removed in (
        'name="seniority" placeholder',
        'name="work_model" placeholder',
        'name="sources" placeholder',
    ):
        assert removed not in html


def test_step_navigation_and_upload() -> None:
    html = client.get("/").text
    nav = html.split("<nav", 1)[1].split("</nav>", 1)[0]
    assert html.index("<nav") < html.index("<section")
    for step in ("perfil", "busca", "vagas", "rascunho", "exportacao"):
        assert f'href="#{step}"' in nav
        assert f'id="view-{step}"' in html
    assert 'accept=".pdf,.docx"' in html
    assert 'type="file"' in html
    for field in ("file_path", "profile_id", "job_id", "draft_id"):
        assert field not in html


def test_review_precedes_approval_and_download() -> None:
    html = client.get("/").text
    assert html.index('id="resume"') < html.index('id="checks"') < html.index('id="approve"')
    assert 'id="approve" disabled' in html
    assert "Baixar currículo" in html
    assert "110 linhas" not in html
    assert client.get("/ui/resume.js").status_code == 200


def test_jobs_list_endpoint_contract() -> None:
    response = client.get("/api/jobs/list?workspace_id=default")
    assert response.status_code == 200
    data = response.json()
    assert "jobs" in data


def test_jobs_search_endpoint_contract() -> None:
    response = client.get("/api/jobs/search?workspace_id=default&title=python")
    assert response.status_code == 200
    data = response.json()
    assert "jobs" in data


def test_drafts_generate_endpoint_contract() -> None:
    response = client.post(
        "/api/drafts/generate", json={"profile_id": "p1", "job_id": "j1"}
    )
    assert response.status_code != 500


def test_applications_approve_endpoint_contract() -> None:
    response = client.post("/api/applications/approve", json={"draft_id": "d1"})
    assert response.status_code != 500


def test_ui_recommends_docx_for_ats():
    assert "DOCX para sistemas ATS" in client.get("/").text
    script = client.get("/ui/app.js").text
    assert "item.origin_phrase" in script and '"iframe"' in script
