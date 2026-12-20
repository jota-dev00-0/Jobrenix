(() => {
  "use strict";

  const API_BASE = "/api";
  const STATE_KEY = "ai-ats-profile-context";
  const EXPORT_KEY = "ai-ats-export-draft";
  const state = {
    jobs: [],
    selectedJobId: null,
    selectedJobTitle: null,
    selectedJobUrl: null,
    selectedProfileId: null,
    exportDraftId: null,
    previewUrl: null,
    draftTimer: null,
  };

  const $ = (id) => document.getElementById(id);

  function clearResult(id) {
    const el = $(id);
    if (el) el.textContent = "";
  }

  function setLoading(id, active) {
    const el = $(id);
    if (el) el.hidden = !active;
  }

  function setNotice(id, kind, message) {
    const el = $(id);
    if (!el) return;
    el.className = kind ? `notice ${kind}` : "notice";
    el.textContent = message;
  }

  function updateJobLink(jobId = state.selectedJobId, jobUrl = state.selectedJobUrl, title = state.selectedJobTitle) {
    const el = $("job-link");
    const copy = $("copy-job-link");
    if (el) {
      if (jobUrl) {
        el.textContent = `Vaga${title ? `: ${title}` : ""}: ${jobUrl}`;
      } else if (jobId) {
        el.textContent = `Vaga ${jobId} sem link disponível no retorno.`;
      } else {
        el.textContent = "Vaga: nenhuma selecionada ainda.";
      }
    }
    if (copy) {
      copy.disabled = !jobUrl;
      copy.textContent = "Copiar link da vaga";
    }
  }

  function rememberSelectedJob(job) {
    if (!job || !job.id) return;
    state.selectedJobId = job.id;
    state.selectedJobTitle = job.title || null;
    state.selectedJobUrl = job.job_url || job.source_url || job.url || null;
    updateJobLink();
  }

  async function copyJobLink() {
    if (!state.selectedJobUrl) return;
    const copy = $("copy-job-link");
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(state.selectedJobUrl);
      } else {
        const input = document.createElement("textarea");
        input.value = state.selectedJobUrl;
        document.body.appendChild(input);
        input.select();
        document.execCommand("copy");
        input.remove();
      }
      if (copy) {
        copy.textContent = "Link copiado!";
        window.setTimeout(() => {
          copy.textContent = "Copiar link da vaga";
        }, 1800);
      }
    } catch (err) {
      if (copy) copy.textContent = `Falha ao copiar: ${err.message}`;
    }
  }

  function setProfileContext(profileId, confirmed, persist = true) {
    state.selectedProfileId = profileId;
    for (const id of ["confirm-profile-id", "draft-profile-id", "approve-profile-id"]) {
      const el = $(id);
      if (el) el.value = profileId;
    }
    setNotice(
      "profile-status",
      confirmed ? "success" : "warning",
      confirmed
        ? `Perfil confirmado: ${profileId}. ID preenchido no Rascunho e na Exportação.`
        : `Perfil importado e salvo: ${profileId}. Confirme para liberar o rascunho.`
    );
    setNotice(
      "draft-profile-status",
      confirmed ? "success" : "warning",
      confirmed
        ? `Perfil confirmado: ${profileId}. Pronto para gerar o rascunho.`
        : `Perfil importado (ID ${profileId}), pendente de confirmação. Confirme na aba Perfil.`
    );
    setNotice(
      "export-profile-id",
      confirmed ? "success" : "warning",
      confirmed
        ? `Perfil confirmado: ${profileId}`
        : `Perfil importado (pendente de confirmação): ${profileId}`
    );
    const generateButton = document.querySelector('#form-generate button[type="submit"]');
    if (generateButton) generateButton.disabled = !confirmed;
    if (persist) {
      try {
        localStorage.setItem(STATE_KEY, JSON.stringify({ id: profileId, confirmed }));
      } catch {
        return;
      }
    }
  }

  function restoreProfileContext() {
    try {
      const raw = localStorage.getItem(STATE_KEY);
      if (!raw) return;
      const saved = JSON.parse(raw);
      if (saved && saved.id) setProfileContext(saved.id, Boolean(saved.confirmed), false);
    } catch {
      return;
    }
  }

  function renderExportPreview(fmt, data) {
    const container = $("export-preview");
    if (!container) return;
    container.innerHTML = "";
    if (state.previewUrl) {
      URL.revokeObjectURL(state.previewUrl);
      state.previewUrl = null;
    }
    if (fmt === "md") {
      const pre = document.createElement("pre");
      pre.textContent = data;
      container.appendChild(pre);
      return;
    }
    const url = URL.createObjectURL(data);
    state.previewUrl = url;
    const img = document.createElement("img");
    img.src = url;
    img.alt = `Prévia ${fmt.toUpperCase()}`;
    container.appendChild(img);
  }

  async function loadExportPreview() {
    const container = $("export-preview");
    const button = $("download-preview");
    if (button) button.disabled = true;
    const draftId = state.exportDraftId || $("approve-draft-id").value.trim();
    if (!container) return;
    if (!draftId) {
      container.textContent = "Informe ou aprove um draft para ver a prévia.";
      return;
    }
    const fmt = $("export-format").value.trim() || "pdf";
    container.textContent = `Carregando prévia ${fmt.toUpperCase()}...`;
    try {
      const url = `${API_BASE}/exports/${encodeURIComponent(draftId)}/preview?fmt=${fmt}`;
      const response = await fetch(url);
      if (!response.ok) {
        const detail = await response.text();
        throw new Error(detail || response.statusText);
      }
      if (fmt === "md") {
        renderExportPreview(fmt, await response.text());
      } else {
        renderExportPreview(fmt, await response.blob());
      }
      if (button) {
        button.dataset.downloadUrl = `${API_BASE}/exports/${encodeURIComponent(draftId)}/download?fmt=${fmt}`;
        button.dataset.downloadName = `curriculo.${fmt}`;
        button.disabled = false;
        button.textContent = `Baixar prévia ${fmt.toUpperCase()}`;
      }
    } catch (err) {
      container.textContent = `Erro na prévia: ${err.message}`;
    }
  }

  function restoreExportContext() {
    try {
      const saved = localStorage.getItem(EXPORT_KEY);
      if (!saved) return;
      state.exportDraftId = saved;
      const input = $("approve-draft-id");
      if (input) input.value = saved;
      loadExportPreview();
    } catch {
      return;
    }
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

  function parseCsv(value) {
    return value
      .split(",")
      .map((item) => item.trim())
      .filter(Boolean);
  }

  function renderSourceStatus(sources) {
    const el = $("source-status");
    if (!el) return;
    if (!sources || !sources.length) {
      el.textContent = "Nenhuma fonte consultada.";
      return;
    }
    const lines = sources.map((s) => {
      const parts = [
        `fonte=${s.source}`,
        `status=${s.status}`,
        `configurada=${s.configured ? "sim" : "nao"}`,
        `resultados=${s.results_count ?? 0}`,
      ];
      if (s.error) parts.push(`erro=${s.error}`);
      return parts.join(" | ");
    });
    el.textContent = lines.join("\n");
  }

  function renderJobList() {
    const list = $("job-list");
    list.innerHTML = "";
    state.jobs.forEach((job) => {
      const li = document.createElement("li");
      li.className = "job-item";
      const company = job.company || "Empresa desconhecida";
      const location = job.location ? ` (${job.location})` : "";
      li.textContent = `${job.title} — ${company}${location}`;
      if (job.id === state.selectedJobId) li.classList.add("selected");
      li.addEventListener("click", () => {
        rememberSelectedJob(job);
        document.querySelectorAll(".job-item").forEach((el) => el.classList.remove("selected"));
        li.classList.add("selected");
        const draftJob = $("draft-job-id");
        if (draftJob) draftJob.value = job.id;
        analyzeJob(job.id);
      });
      list.appendChild(li);
    });
  }

  async function refreshJobs() {
    try {
      const data = await call("GET", "/jobs/list");
      state.jobs = (data && data.jobs) || [];
      if (!state.selectedJobId && state.jobs[0]) rememberSelectedJob(state.jobs[0]);
      renderJobList();
      return data;
    } catch (err) {
      return { error: err.message };
    }
  }

  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      view(tab.dataset.view);
      if (tab.dataset.view === "jobs") refreshJobs();
      if (tab.dataset.view === "export") loadExportPreview();
    });
  });

  $("form-import").addEventListener("submit", async (event) => {
    event.preventDefault();
    clearResult("profile-result");
    const file_path = $("file-path").value.trim();
    try {
      const data = await call("POST", "/profiles/import", { file_path });
      $("profile-result").textContent = JSON.stringify(data, null, 2);
      if (data?.persisted === false) {
        setNotice(
          "profile-status",
          "error",
          `Falha ao salvar o perfil: ${data.persistence_error || "erro desconhecido"}`
        );
        return;
      }
      const profileId = data?.profile?.id;
      if (profileId) setProfileContext(profileId, false);
    } catch (err) {
      $("profile-result").textContent = "Erro: " + err.message;
      setNotice("profile-status", "error", `Falha na importação: ${err.message}`);
    }
  });

  $("form-confirm").addEventListener("submit", async (event) => {
    event.preventDefault();
    clearResult("profile-result");
    const profileId = $("confirm-profile-id").value.trim();
    try {
      const data = await call("POST", `/profiles/${encodeURIComponent(profileId)}/confirm`);
      $("profile-result").textContent = JSON.stringify(data, null, 2);
      const confirmedId = data?.profile?.id || profileId;
      setProfileContext(confirmedId, true);
      setNotice(
        "profile-status",
        "success",
        `Perfil confirmado: ${confirmedId}. ID preenchido no Rascunho e na Exportação.`
      );
    } catch (err) {
      $("profile-result").textContent = "Erro: " + err.message;
      setNotice("profile-status", "error", `Falha na confirmação: ${err.message}`);
    }
  });

  $("form-search").addEventListener("submit", async (event) => {
    event.preventDefault();
    clearResult("search-result");
    clearResult("source-status");
    const form = event.target;
    const payload = {
      role: form.role.value.trim(),
      location: form.location.value.trim() || null,
      seniority: form.seniority.value.trim() || null,
      work_model: form.work_model.value.trim() || null,
      technologies: parseCsv(form.technologies.value || ""),
      limit: Number(form.limit.value || 15),
    };
    const source = form.sources.value.trim();
    if (source) payload.sources = [source];

    const submit = form.querySelector('button[type="submit"]');
    setLoading("search-loading", true);
    if (submit) submit.disabled = true;
    try {
      const data = await call("POST", "/jobs/discover", payload);
      renderSourceStatus(data?.sources || []);
      state.jobs = (data && data.jobs) || [];
      rememberSelectedJob(state.jobs[0]);
      if (!state.jobs[0]) state.selectedJobId = null;
      renderJobList();
      $("search-result").textContent = JSON.stringify(
        {
          total_found: data?.total_found ?? 0,
          total_persisted: data?.total_persisted ?? 0,
          filters: data?.filters ?? payload,
          jobs: state.jobs,
        },
        null,
        2
      );
      const found = data?.total_persisted ?? 0;
      setNotice(
        "jobs-status",
        found > 0 ? "success" : "warning",
        found > 0
          ? `Consulta concluída: ${found} vaga(s) encontrada(s).`
          : "Consulta concluída, mas nenhuma vaga foi encontrada com esses filtros."
      );
      view("jobs");
    } catch (err) {
      $("search-result").textContent = "Erro: " + err.message;
      setNotice("jobs-status", "error", `Falha na consulta de vagas: ${err.message}`);
      view("jobs");
    } finally {
      setLoading("search-loading", false);
      if (submit) submit.disabled = false;
    }
  });

  async function analyzeJob(jobId) {
    clearResult("analysis-result");
    try {
      const data = await call("POST", `/jobs/analyze?job_id=${encodeURIComponent(jobId)}`);
      $("analysis-result").textContent = JSON.stringify(data, null, 2);
    } catch (err) {
      $("analysis-result").textContent = "Erro: " + err.message;
    }
  }

  $("form-generate").addEventListener("submit", async (event) => {
    event.preventDefault();
    clearResult("draft-result");
    const form = event.target;
    const submit = form.querySelector('button[type="submit"]');
    const payload = {
      profile_id: form.profile_id.value.trim(),
      job_id: form.job_id.value.trim(),
    };
    const label = $("draft-loading-label");
    let seconds = 0;
    if (label) label.textContent = "Gerando rascunho com IA... 0s";
    setLoading("draft-loading", true);
    if (submit) submit.disabled = true;
    state.draftTimer = window.setInterval(() => {
      seconds += 1;
      if (label) label.textContent = `Gerando rascunho com IA... ${seconds}s`;
    }, 1000);
    try {
      const data = await call("POST", "/drafts/generate", payload);
      $("draft-result").textContent = JSON.stringify(data, null, 2);
      if (data?.job_url) {
        state.selectedJobUrl = data.job_url;
        updateJobLink();
      }
      if (data && data.draft_id) {
        $("approve-draft-id").value = data.draft_id;
        setNotice(
          "export-profile-id",
          "success",
          `Perfil confirmado: ${payload.profile_id} · Rascunho: ${data.draft_id}`
        );
      }
    } catch (err) {
      $("draft-result").textContent = "Erro: " + err.message;
    } finally {
      window.clearInterval(state.draftTimer);
      state.draftTimer = null;
      setLoading("draft-loading", false);
      if (submit) submit.disabled = false;
    }
  });

  $("form-approve").addEventListener("submit", async (event) => {
    event.preventDefault();
    clearResult("export-result");
    const draft_id = $("approve-draft-id").value.trim();
    try {
      const data = await call("POST", "/applications/approve", { draft_id });
      $("export-result").textContent = JSON.stringify(data, null, 2);
      state.exportDraftId = data?.draft?.id || data?.application?.draft_id || draft_id;
      $("approve-draft-id").value = state.exportDraftId;
      if (data?.job_url) {
        state.selectedJobUrl = data.job_url;
        state.selectedJobId = data?.job_id || state.selectedJobId;
        state.selectedJobTitle = data?.draft?.job_title || state.selectedJobTitle;
        updateJobLink();
      }
      if (data?.profile_id) setProfileContext(data.profile_id, true);
      setNotice(
        "export-profile-id",
        "success",
        `Perfil confirmado: ${data?.profile_id || state.selectedProfileId || "—"} · Rascunho: ${state.exportDraftId}`
      );
      try {
        localStorage.setItem(EXPORT_KEY, state.exportDraftId);
      } catch {
        setNotice("export-profile-id", "warning", "Prévia disponível, mas não persistida no navegador.");
      }
      loadExportPreview();
    } catch (err) {
      $("export-result").textContent = "Erro: " + err.message;
      setNotice("export-profile-id", "error", `Falha na aprovação: ${err.message}`);
    }
  });

  $("export-format").addEventListener("change", loadExportPreview);
  $("load-preview").addEventListener("click", loadExportPreview);
  $("copy-job-link").addEventListener("click", copyJobLink);
  $("download-preview").addEventListener("click", () => {
    const button = $("download-preview");
    const url = button?.dataset.downloadUrl;
    if (!url) return;
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = button.dataset.downloadName || "curriculo.pdf";
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
  });

  restoreProfileContext();
  restoreExportContext();
  updateJobLink();
  view("profile");
  refreshJobs();
})();
