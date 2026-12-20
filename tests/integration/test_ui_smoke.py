from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_index_served() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "AI Career Agent" in response.text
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

    app_js = client.get("/ui/app.js").text
    assert "form.limit.value || 15" in app_js
    assert "payload.sources = [source]" in app_js


def test_search_ui_shows_loading_and_jobs_notice() -> None:
    html = client.get("/").text
    for expected in (
        'id="search-loading"',
        'class="progress"',
        'id="jobs-status"',
        'role="status"',
    ):
        assert expected in html

    css = client.get("/ui/styles.css").text
    for expected in (
        "[hidden]",
        "@keyframes progress-slide",
        ".notice.success",
        ".notice.error",
    ):
        assert expected in css

    app_js = client.get("/ui/app.js").text
    for expected in (
        'setLoading("search-loading", true)',
        'setLoading("search-loading", false)',
        'setNotice("jobs-status", "error"',
        'found > 0 ? "success" : "warning"',
    ):
        assert expected in app_js


def test_profile_id_is_prefilled_from_import_and_confirm() -> None:
    html = client.get("/").text
    for expected in (
        'id="confirm-profile-id"',
        'id="profile-status"',
        'id="draft-profile-id"',
        'id="draft-profile-status"',
        'id="draft-loading"',
        'id="draft-loading-label"',
        'id="approve-profile-id"',
        'id="approve-draft-id"',
        'id="job-link"',
        'id="copy-job-link"',
        'id="export-format"',
        'id="load-preview"',
        '<option value="pdf">PDF</option>',
        '<option value="docx">DOCX</option>',
        '<option value="md">MD</option>',
        'id="export-preview"',
        'id="download-preview"',
        'id="export-profile-id"',
    ):
        assert expected in html

    app_js = client.get("/ui/app.js").text
    for expected in (
        "function setProfileContext(profileId, confirmed, persist = true)",
        '["confirm-profile-id", "draft-profile-id", "approve-profile-id"]',
        "setNotice(\n      \"profile-status\"",
        "localStorage.setItem(STATE_KEY",
        "restoreProfileContext()",
        "data?.persisted === false",
        "setProfileContext(profileId, false)",
        "setProfileContext(confirmedId, true)",
        "generateButton.disabled = !confirmed",
        "setNotice(\n      \"draft-profile-status\"",
        "function updateJobLink(",
        "function copyJobLink()",
        "setLoading(\"draft-loading\", true)",
        "Gerando rascunho com IA... ${seconds}s",
        "window.clearInterval(state.draftTimer)",
        "`Perfil confirmado: ${payload.profile_id} · Rascunho: ${data.draft_id}`",
        "function loadExportPreview()",
        "/preview?fmt=${fmt}",
        "/download?fmt=${fmt}",
        "renderExportPreview(fmt, await response.text())",
        "renderExportPreview(fmt, await response.blob())",
        '$("export-format").addEventListener("change", loadExportPreview)',
        '$("load-preview").addEventListener("click", loadExportPreview)',
        '$("copy-job-link").addEventListener("click", copyJobLink)',
        '$("download-preview").addEventListener("click"',
    ):
        assert expected in app_js
    assert "!draftProfile.value" not in app_js


def test_export_preview_styles_served() -> None:
    css = client.get("/ui/styles.css").text
    for expected in (
        ".export-preview",
        ".export-preview img",
        ".export-preview pre",
        ".download-button",
        ".job-link",
        ".secondary-button",
    ):
        assert expected in css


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
