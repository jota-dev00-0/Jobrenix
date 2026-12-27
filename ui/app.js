import {add, list, resume, checks} from "./resume.js";

const $ = id => document.getElementById(id);
const encode = encodeURIComponent;
const profileKey = "ai-ats-profile-context";
const exportKey = "ai-ats-export-draft";
const selectionKey = "ai-ats-job";
function read(key) {
  try { return localStorage.getItem(key); } catch { return null; }
}
function save(key, value) {
  try { localStorage.setItem(key, value); }
  catch { $("storage").textContent = "Armazenamento indisponível. Mantenha esta página aberta."; }
}
let profile, job, draftId, approvedJob;
let exportId = read(exportKey);
let searched = false;
let currentSearchId = null;
let revision = 0;
const tabs = [...document.querySelectorAll("nav a")];

function sync() {
  const done = [profile?.confirmed, searched, job, !$("review").hidden, exportId];
  tabs.forEach((tab, i) => {
    tab.classList.toggle("done", Boolean(done[i]));
    tab.title = done[i] ? "Etapa concluída" : "";
  });
  $("generate").disabled = !profile?.confirmed || !job || busy.has("generate") || busy.has("approve");
  $("approve").disabled = !draftId || $("review").hidden || busy.has("approve") || exportId === draftId;
  $("refresh").disabled = busy.has("refresh") || busy.has("search");
  $("confirm").disabled = busy.has("file") || busy.has("confirm");
  $("file").disabled = $("confirm").disabled;
}

function navigate() {
  const active = tabs.find(tab => tab.hash === location.hash) || tabs[0];
  for (const tab of tabs) {
    $("view-" + tab.hash.slice(1)).hidden = tab !== active;
    if (tab === active) tab.setAttribute("aria-current", "step");
    else tab.removeAttribute("aria-current");
  }
  const heading = document.querySelector("section:not([hidden]) h2");
  heading.tabIndex = -1;
  heading.focus({preventScroll:true});
  window.scrollTo(0, 0);
  active.scrollIntoView({block:"nearest", inline:"nearest"});
  if (active.hash === "#exportacao" && exportId) preview();
}
window.addEventListener("hashchange", navigate);
tabs.forEach(tab => tab.onclick = () => { if (tab.hash === location.hash) navigate(); });

function explain(error) {
  const detail = JSON.stringify(error.detail || "");
  if (/profile not found/i.test(detail)) return "Perfil não encontrado. Importe o currículo novamente.";
  if (/must be confirmed/i.test(detail)) return "Confirme o perfil antes de gerar o currículo.";
  if (/job not found/i.test(detail)) return "Vaga não encontrada. Faça outra busca.";
  if (/draft not found|validation failed/i.test(detail)) return "Rascunho indisponível ou inválido. Gere outro na Revisão.";
  if (/max size/i.test(detail) || error.status === 413) return "Arquivo muito grande. Selecione um arquivo menor.";
  if (/file|mime|text found/i.test(detail)) return "Não foi possível ler o arquivo. Escolha um PDF ou DOCX com texto.";
  if (error.status === 422) return "Não foi possível validar os dados. Confira os campos e tente novamente.";
  if (error.status === 503) return "Serviço indisponível. Tente novamente em instantes.";
  return "Não foi possível concluir a ação. Verifique a conexão e tente novamente.";
}

async function api(path, body) {
  const options = {};
  if (body !== undefined) {
    options.method = "POST";
    if (body instanceof FormData) options.body = body;
    else {
      options.headers = {"Content-Type":"application/json"};
      options.body = JSON.stringify(body);
    }
  }
  const response = await fetch("/api" + path, options);
  const data = await response.json().catch(() => null);
  if (!response.ok || !data) throw {status:response.status, detail:data?.detail};
  return data;
}

const busy = new Set();
async function run(id, status, label, action, current = () => true) {
  if (busy.has(id)) return;
  busy.add(id);
  $(id).disabled = true;
  sync();
  const notice = $(status);
  notice.className = "loading";
  notice.textContent = label;
  try {
    await action();
    if (current() && notice.textContent === label) notice.textContent = "";
  } catch (error) {
    if (current()) {
      notice.className = "error";
      notice.textContent = explain(error);
    }
  } finally {
    if (current()) notice.classList.remove("loading");
    busy.delete(id);
    $(id).disabled = false;
    sync();
  }
}

function resetReview() {
  revision++;
  draftId = null;
  $("review").hidden = true;
  $("draft-status").textContent = $("approval-status").textContent = "";
  const context = $("context");
  context.replaceChildren();
  if (profile?.confirmed) add(context, "p", profile.contact?.full_name || "Perfil confirmado");
  else add(context, "a", "Importe e confirme seu perfil").href = "#perfil";
  if (job) jobHeading(context, job);
  else add(context, "a", "Selecione uma vaga").href = "#vagas";
  sync();
}

function showProfile(value) {
  profile = value;
  save(profileKey, JSON.stringify({id:value.id, confirmed:value.confirmed}));
  $("profile-card").hidden = false;
  resume($("profile"), value);
  $("confirm").hidden = value.confirmed;
  $("next").hidden = !value.confirmed;
  $("profile-status").textContent = value.confirmed ? "Perfil confirmado." : "Confira os dados e confirme seu perfil.";
  resetReview();
}

function upload(file) {
  if ($("file").disabled) return;
  $("file").value = "";
  if (!file?.size || !/\.(pdf|docx)$/i.test(file.name)) {
    $("profile-status").textContent = "Escolha um arquivo PDF ou DOCX com conteúdo.";
    return;
  }
  run("file", "profile-status", "Importando currículo…", async () => {
    const body = new FormData();
    body.append("file", file);
    const data = await api("/profiles/import", body);
    if (data.persisted === false) throw {status:503};
    showProfile(data.profile);
  });
}
$("file").onchange = event => upload(event.target.files[0]);
$("file").oncancel = () => upload();
$("drop").ondragover = event => {
  event.preventDefault();
  $("drop").classList.add("over");
};
$("drop").ondragleave = () => $("drop").classList.remove("over");
$("drop").ondrop = event => {
  event.preventDefault();
  $("drop").classList.remove("over");
  upload(event.dataTransfer.files[0]);
};
$("confirm").onclick = () => run("confirm", "profile-status", "Confirmando perfil…", async () => {
  showProfile((await api("/profiles/" + encode(profile.id) + "/confirm", {})).profile);
});

function jobUrl(item) {
  for (const raw of [item?.apply_url, item?.job_url, item?.source_url, item?.url]) {
    if (!URL.canParse(raw)) continue;
    const url = new URL(raw);
    if (["https:", "http:"].includes(url.protocol)) return url.href;
  }
}
function link(parent, item) {
  const url = jobUrl(item);
  if (!url) return add(parent, "span", "Link indisponível");
  const anchor = add(parent, "a", "Abrir anúncio");
  anchor.href = url;
  anchor.target = "_blank";
  anchor.rel = "noopener noreferrer";
}
function jobHeading(parent, item) {
  add(parent, "h3", [item.title, item.company].filter(Boolean).join(" · "));
  link(parent, item);
}
const sourceName = key => ({radar_empregos:"Radar de Empregos", jooble:"Jooble", serpapi:"SerpAPI", tavily:"Tavily"})[key] || key;
let analysisVersion = 0;
async function select(item, button) {
  const version = ++analysisVersion;
  const panel = $("analysis");
  job = item;
  save(selectionKey, item?.id || "");
  resetReview();
  $("detail").hidden = !job;
  if (!job) return;
  for (const control of $("jobs").querySelectorAll("button")) {
    control.setAttribute("aria-pressed", String(control === button));
    control.disabled = control === button;
  }
  panel.replaceChildren();
  jobHeading(panel, item);
  const status = add(panel, "p", "Analisando vaga…");
  try {
    const data = await api("/jobs/analyze?job_id=" + encode(item.id), {});
    if (version !== analysisVersion) return;
    if (data.job_url) item.job_url = data.job_url;
    panel.replaceChildren();
    jobHeading(panel, item);
    const a = data.analysis;
    if (a.message) add(panel, "p", a.message);
    list(panel, "Obrigatórios", a.required_skills?.length ? a.required_skills : ["Não informados"]);
    list(panel, "Desejáveis", a.nice_to_have?.length ? a.nice_to_have : ["Não informados"]);
    const responsibilities = a.responsibilities?.filter(text =>
      text !== "Perform " + item.title + " responsibilities");
    list(panel, "Responsabilidades", responsibilities?.length ? responsibilities : ["Não informado"]);
    if (profile?.confirmed) {
      try {
        const result = await api("/jobs/match", {job_id:item.id, profile_id:profile.id});
        if (version !== analysisVersion) return;
        const assessment = result.assessment;
        add(panel, "p", `Cobertura de evidências ${Math.round(assessment.coverage * 100)}%`);
        list(panel, "Atendidos", assessment.matched.map(entry => entry.requirement));
        list(panel, "Lacunas", assessment.gaps.map(entry => entry.requirement));
        if (assessment.message) add(panel, "p", assessment.message);
      } catch (matchError) {
        add(panel, "p", explain(matchError));
      }
    }
  } catch (error) {
    if (version === analysisVersion) status.textContent = explain(error);
  } finally {
    if (version === analysisVersion) button.disabled = false;
  }
}

function showJobs(items, preferred) {
  const root = $("jobs");
  root.replaceChildren();
  $("empty").hidden = items.length > 0;
  const chosen = items.find(item => item.id === preferred) || items[0];
  let selected;
  for (const item of items) {
    const card = add(root, "article", "");
    const button = add(card, "button", item.title);
    button.onclick = () => {
      select(item, button);
      if (matchMedia("(max-width: 47.99rem)").matches) {
        $("detail").tabIndex = -1;
        $("detail").focus();
        $("detail").scrollIntoView();
      }
    };
    if (item === chosen) selected = button;
    add(button, "span", item.location || "Local não informado");
    const status = {active:"Ativa", expired:"Expirada"}[item.status] || "Não verificada";
    add(card, "p", [item.origin_phrase, status].filter(Boolean).join(" · "));
    link(card, item);
  }
  select(chosen, selected);
}

let listVersion = 0;
function refresh() {
  const version = ++listVersion;
  run("refresh", "jobs-status", "Carregando vagas…", async () => {
    const data = await api("/jobs/list");
    if (version !== listVersion) return;
    showJobs(data.jobs, job?.id || read(selectionKey));
    $("jobs-status").textContent = data.jobs.length ? "Vagas salvas disponíveis — " + data.jobs.length : "Nenhuma vaga salva. Inicie uma busca.";
  }, () => version === listVersion);
}
$("refresh").onclick = refresh;
$("job-order").onchange = () => {
  if (!currentSearchId) return;
  const searchId = currentSearchId;
  run("order", "jobs-status", "Ordenando vagas…", async () => {
    const data = await api("/jobs/search-session/" + encode(searchId) +
      "?mode=" + encode($("job-order").value));
    if (searchId !== currentSearchId) return;
    showJobs(data.jobs, job?.id);
    $("jobs-status").textContent = "Ordem atualizada sem nova busca.";
  });
};

$("form-search").onsubmit = event => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.target));
  payload.limit = Number(payload.limit);
  payload.days = payload.days ? Number(payload.days) : null;
  payload.hide_unknown = payload.hide_unknown === "true";
  if (profile?.confirmed) payload.profile_id = profile.id;
  payload.technologies = payload.technologies.split(",").map(t => t.trim()).filter(Boolean);
  if (payload.sources) payload.sources = [payload.sources];
  else delete payload.sources;
  for (const key of ["location","seniority","work_model"]) payload[key] ||= null;
  run("search", "search-status", "Consultando fontes…", async () => {
    const data = await api("/jobs/discover", payload);
    listVersion++;
    searched = true;
    currentSearchId = data.search_id || null;
    $("job-order").disabled = !currentSearchId;
    $("job-order").value = profile?.confirmed ? "relevance" : "recent";
    $("sources").replaceChildren();
    add($("sources"), "strong", "Última busca · Encontradas — " + data.total_found + " · Salvas — " + data.total_persisted);
    if (data.discarded_by_date) add($("sources"), "p", "Descartadas pelo período — " + data.discarded_by_date);
    for (const s of data.sources || []) {
      const message = s.status === "error" ? "Falha na consulta. Tente novamente." :
        s.status === "skipped" ? (s.configured ? "Consulta ignorada" : "Fonte não configurada") :
        "Resultados — " + s.results_count;
      add($("sources"), "p", sourceName(s.source) + " · " + message);
    }
    $("jobs-status").className = "";
    $("jobs-status").textContent = data.jobs.length ? "Vagas exibidas — " + data.jobs.length : "Nenhuma vaga disponível. Ajuste os filtros.";
    showJobs(data.jobs);
    location.hash = "vagas";
  });
};

for (const control of document.querySelectorAll('input[name="job-input"]')) {
  control.onchange = () => {
    const manual = document.querySelector('input[name="job-input"]:checked')?.value === "manual";
    $("manual-job-form").hidden = !manual;
    $("manual-match").hidden = !manual || !job || job.source !== "manual";
  };
}

$("manual-resolve").onclick = () => {
  run("manual-resolve", "manual-status", "Consultando link…", async () => {
    const data = await api("/jobs/resolve-url", {url: $("manual-url").value.trim()});
    if (data.preview) {
      $("manual-title").value = data.preview.title || "";
      $("manual-company").value = data.preview.company || "";
      $("manual-description").value = data.preview.description || "";
      $("manual-status").textContent = "Vaga encontrada. Revise os campos antes de salvar.";
    } else {
      $("manual-description").focus();
      $("manual-status").textContent = data.reason || "Cole a descrição da vaga.";
    }
  });
};

$("manual-job-form").onsubmit = event => {
  event.preventDefault();
  run("manual", "manual-status", "Salvando vaga…", async () => {
    const data = await api("/jobs/manual", {
      title: $("manual-title").value.trim(),
      company: $("manual-company").value.trim(),
      description: $("manual-description").value.trim(),
      source_url: $("manual-url").value.trim() || null,
    });
    job = data.job;
    resetReview();
    $("manual-match").hidden = false;
    const context = $("context");
    context.replaceChildren();
    jobHeading(context, job);
    $("manual-status").textContent = "Vaga salva no histórico. Você pode ver o cruzamento ou gerar o currículo.";
    sync();
  });
};

$("manual-history").onclick = () => {
  run("manual-history", "manual-status", "Carregando histórico…", async () => {
    const data = await api("/jobs/history");
    const root = $("manual-history-list");
    root.replaceChildren();
    for (const item of data.jobs.filter(candidate => candidate.source === "manual")) {
      const button = add(root, "button", [item.title, item.company].filter(Boolean).join(" · "));
      button.onclick = () => {
        job = item;
        resetReview();
        $("manual-match").hidden = false;
        const context = $("context");
        context.replaceChildren();
        jobHeading(context, job);
        sync();
      };
    }
  });
};

$("manual-match").onclick = () => {
  run("manual-match", "manual-status", "Comparando perfil e vaga…", async () => {
    const data = await api("/jobs/match", {job_id: job.id, profile_id: profile.id});
    const assessment = data.assessment;
    const panel = $("manual-assessment");
    panel.replaceChildren();
    add(panel, "p", `Cobertura de evidências ${Math.round(assessment.coverage * 100)}%`);
    list(panel, "Atendidos", assessment.matched.map(item => item.requirement));
    list(panel, "Lacunas", assessment.gaps.map(item => item.requirement));
    list(panel, "Justificativas", assessment.justifications);
    if (assessment.message) add(panel, "p", assessment.message);
  });
};

$("generate").onclick = () => {
  resetReview();
  const version = revision;
  run("generate", "draft-status", "Gerando rascunho com IA…", async () => {
    const data = await api("/drafts/generate", {profile_id:profile.id, job_id:job.id});
    if (version !== revision) return;
    if (data.job_url) {
      job.job_url = data.job_url;
      const context = $("context");
      context.replaceChildren();
      add(context, "p", profile.contact?.full_name || "Perfil confirmado");
      jobHeading(context, job);
    }
    const rendered = resume($("resume"), data.draft.content);
    checks($("checks"), data);
    $("review").hidden = false;
    if (rendered && data.validation.ok === true) draftId = data.draft_id;
    $("draft-status").textContent = rendered ? "Confira o currículo e a validação abaixo." :
      "Rascunho vazio. Confira seu perfil e tente novamente.";
  }, () => version === revision);
};

$("approve").onclick = () => {
  if (!draftId || $("approve").disabled) return;
  const version = revision;
  const id = draftId;
  const item = job;
  run("approve", "approval-status", "Aprovando currículo…", async () => {
    const data = await api("/applications/approve", {draft_id:id});
    exportId = id;
    approvedJob = {title:item.title, company:item.company, job_url:jobUrl(data) || jobUrl(item)};
    save(exportKey, id);
    save(exportKey + "-job", JSON.stringify({id, job:approvedJob}));
    showExport();
    if (version === revision) {
      $("approval-status").textContent = "Currículo aprovado.";
      if (location.hash === "#exportacao") preview();
      else location.hash = "exportacao";
    }
  }, () => version === revision);
};

function showExport() {
  $("pending").hidden = true;
  $("export").hidden = false;
  $("approved").textContent = "Currículo aprovado para exportação.";
  if (approvedJob) jobHeading($("approved"), approvedJob);
  $("copy").disabled = !jobUrl(approvedJob);
  $("copy-status").textContent = "";
  $("preview").replaceChildren();
  $("download").removeAttribute("href");
}

$("copy").onclick = async () => {
  try {
    await navigator.clipboard.writeText(jobUrl(approvedJob));
    $("copy-status").textContent = "Link copiado.";
  } catch {
    $("copy-status").textContent = "Não foi possível copiar. Abra o anúncio e copie o endereço.";
  }
};

let previewVersion = 0;
let imageUrl;
async function preview() {
  const version = ++previewVersion;
  const fmt = $("format").value;
  const base = "/api/exports/" + encode(exportId);
  const panel = $("preview");
  $("download").href = base + "/download?fmt=" + fmt;
  $("download").download = "curriculo." + fmt;
  $("preview-button").disabled = true;
  panel.textContent = "Carregando prévia…";
  if (imageUrl) URL.revokeObjectURL(imageUrl);
  try {
    const response = await fetch(base + "/preview?fmt=" + fmt);
    if (!response.ok) throw new Error();
    const data = fmt === "md" ? await response.text() : await response.blob();
    if (version !== previewVersion) return;
    panel.replaceChildren();
    if (fmt === "md") add(panel, "pre", data);
    else if (fmt === "pdf") {
      const frame = add(panel, "iframe", "");
      frame.title = "Prévia do currículo em PDF";
      imageUrl = URL.createObjectURL(data);
      frame.src = imageUrl;
    }
    else {
      const img = add(panel, "img", "");
      img.alt = "Prévia do currículo em " + fmt.toUpperCase();
      imageUrl = URL.createObjectURL(data);
      img.src = imageUrl;
    }
  } catch {
    if (version === previewVersion) panel.textContent = "Prévia indisponível. Tente atualizar a prévia.";
  } finally {
    if (version === previewVersion) $("preview-button").disabled = false;
  }
}
$("format").onchange = $("preview-button").onclick = preview;

function saved(key) {
  try { return JSON.parse(read(key)); } catch { return null; }
}
const previous = saved(profileKey);
resetReview();
if (previous?.id) {
  run("file", "profile-status", "Recuperando perfil…", async () => {
    showProfile((await api("/profiles/" + encode(previous.id))).profile);
  });
}
if (exportId) {
  const stored = saved(exportKey + "-job");
  if (stored?.id === exportId) approvedJob = stored.job;
  showExport();
}
navigate();
refresh();
