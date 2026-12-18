(() => {
  "use strict";

  const API_BASE = "/api";
  const state = { jobs: [], selectedJobId: null, selectedProfileId: null };

  const $ = (id) => document.getElementById(id);
  const esc = (v) =>
    String(v ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");

  function clearResult(id) {
    $(id).textContent = "";
  }

  async function call(method, path, body) {
    const options = { method, headers: {} };
    if (body !== undefined) {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body);
    }
    const response = await fetch(API_BASE + path, options);
    let data = null;
    try {
      data = await response.json();
    } catch {
      data = null;
    }
    if (!response.ok) {
      const detail = data && data.detail ? String(data.detail) : response.statusText;
      throw new Error(detail);
    }
    return data;
  }

  function view(name) {
    document.querySelectorAll(".view").forEach((el) => el.classList.remove("active"));
    document.getElementById("view-" + name)?.classList.add("active");
    document.querySelectorAll(".tab").forEach((b) =>
      b.classList.toggle("active", b.dataset.view === name)
    );
  }

  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => view(tab.dataset.view));
  });

  $("form-import").addEventListener("submit", async (event) => {
    event.preventDefault();
    clearResult("profile-result");
    const file_path = $("file-path").value.trim();
    try {
      const data = await call("POST", "/profiles/import", { file_path });
      $("profile-result").textContent = JSON.stringify(data, null, 2);
      state.selectedProfileId = state.selectedProfileId || "default";
    } catch (err) {
      $("profile-result").textContent = "Erro: " + err.message;
    }
  });

  $("form-search").addEventListener("submit", async (event) => {
    event.preventDefault();
    clearResult("search-result");
    const form = event.target;
    const title = form.title.value.trim();
    const location = form.location.value.trim();
    const filters = { title };
    if (location) filters.location = location;
    try {
      const query = new URLSearchParams(filters).toString();
      const data = await call("GET", "/jobs/search?" + query);
      state.jobs = (data && data.jobs) || [];
      state.selectedJobId = state.jobs[0] ? state.jobs[0].id : null;
      renderJobList();
      $("search-result").textContent = JSON.stringify(data, null, 2);
    } catch (err) {
      $("search-result").textContent = "Erro: " + err.message;
    }
  });

  function renderJobList() {
    const list = $("job-list");
    list.innerHTML = "";
    state.jobs.forEach((job) => {
      const li = document.createElement("li");
      li.className = "job-item";
      li.textContent = job.title + " — " + (job.company || "Empresa desconhecida");
      li.addEventListener("click", () => {
        state.selectedJobId = job.id;
        document.querySelectorAll(".job-item").forEach((el) => el.classList.remove("selected"));
        li.classList.add("selected");
        analyzeJob(job.id);
      });
      list.appendChild(li);
    });
  }

  async function analyzeJob(jobId) {
    clearResult("analysis-result");
    try {
      const data = await call("POST", "/jobs/analyze", { job_id: jobId });
      $("analysis-result").textContent = JSON.stringify(data, null, 2);
    } catch (err) {
      $("analysis-result").textContent = "Erro: " + err.message;
    }
  }

  $("form-generate").addEventListener("submit", async (event) => {
    event.preventDefault();
    clearResult("draft-result");
    const form = event.target;
    const profile_id = form.profile_id.value.trim();
    const job_id = form.job_id.value.trim();
    try {
      const data = await call("POST", "/drafts/generate", { profile_id, job_id });
      $("draft-result").textContent = JSON.stringify(data, null, 2);
    } catch (err) {
      $("draft-result").textContent = "Erro: " + err.message;
    }
  });

  $("form-approve").addEventListener("submit", async (event) => {
    event.preventDefault();
    clearResult("export-result");
    const draft_id = $("approve-draft-id").value.trim();
    try {
      const data = await call("POST", "/applications/approve", { draft_id });
      $("export-result").textContent = JSON.stringify(data, null, 2);
    } catch (err) {
      $("export-result").textContent = "Erro: " + err.message;
    }
  });

  view("profile");
})();