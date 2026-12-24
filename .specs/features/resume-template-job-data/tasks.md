# Moldes de currículo e dados das vagas — Tasks

## Execution Protocol (MANDATORY -- do not skip)

Implement these tasks with the `tlc-spec-driven` skill: **activate it by name and follow its Execute flow and Critical Rules.** Do not search for skill files by filesystem path. The skill is the source of truth for the full flow (per-task cycle, sub-agent delegation, the walk, check_proofs, the Verifier and the screens sub-agent).

**If the skill cannot be activated, STOP and tell the user - do not proceed without it.**

---

**Design**: `.specs/features/resume-template-job-data/design.md`
**Status**: Approved
**Approved**: 2026-12-23 - user: "Execute as specs de resume-template-job-data, para template de curriculos, use como base o visual-refs presente em /docs, a execucao esta aprovada por mim"
**Build**: `bash -c 'set -a && . ./.env && set +a && export DATABASE_URL="${DATABASE_URL%/*}/jobrenix_spec_1223" && .venv/bin/python -m pytest -q'`; `bash -c 'set -a && . ./.env && set +a && export DATABASE_URL="${DATABASE_URL%/*}/jobrenix_spec_1223" && .venv/bin/python -m mypy'`; `bash -c 'set -a && . ./.env && set +a && export DATABASE_URL="${DATABASE_URL%/*}/jobrenix_spec_1223" && .venv/bin/python -m ruff check src tests'`
**Run unit**: `bash -c 'set -a && . ./.env && set +a && export DATABASE_URL="${DATABASE_URL%/*}/jobrenix_spec_1223" && .venv/bin/python -m pytest tests/unit -vv -s'`
**Run integration**: `bash -c 'set -a && . ./.env && set +a && export DATABASE_URL="${DATABASE_URL%/*}/jobrenix_spec_1223" && .venv/bin/python -m pytest tests/integration -vv -s'`

---

## Test Coverage Matrix

> Generated from codebase, project guidelines, and spec - confirm before Execute. Guidelines found: `pyproject.toml` (`[tool.pytest.ini_options]`, `[tool.ruff]`, `[tool.mypy]`); no `AGENTS.md`, no `CONTRIBUTING.md`, no CI workflow with test gates - strong defaults applied.

| Code Layer | Required Test Type | Coverage Expectation | Location Pattern | Run Command |
| ---------- | ------------------ | -------------------- | ---------------- | ----------- |
| Domain / business-logic (models plus services `resume_generator`, `profile_import`, `job_analyzer`, `job_normalizer`, `job_origin`, `job_analysis_store`, `document_export`, exporters, templates, adapters) | unit | All branches; 1:1 to spec ACs; every listed edge case has a test; no silent test deletions | `tests/unit/test_*.py` | `bash -c 'set -a; . ./.env; set +a; export DATABASE_URL="${DATABASE_URL%/*}/jobrenix_spec_1223"; .venv/bin/python -m pytest tests/unit -vv -s'` |
| Repository (`job_repo`, `init_db`) | integration | Key query paths + error handling; additive migration idempotence; upsert date/platform/link preservation | `tests/integration/test_*.py` | `bash -c 'set -a; . ./.env; set +a; export DATABASE_URL="${DATABASE_URL%/*}/jobrenix_spec_1223"; .venv/bin/python -m pytest tests/integration -vv -s'` |
| Route / controller / UI flow (`routes_jobs`, `ui/app.js`, `test_ui_smoke.py`) | integration | All routes in scope: happy path + every listed edge case + error/failure paths | `tests/integration/test_ui_smoke.py`, `tests/unit/test_jobs_api.py` | `bash -c 'set -a; . ./.env; set +a; export DATABASE_URL="${DATABASE_URL%/*}/jobrenix_spec_1223"; .venv/bin/python -m pytest tests/integration -vv -s'` |
| Config / schema (DDL, font files, captures) | none | - (build gate only) | - | build gate only |

## Gate Check Commands

> Generated from codebase - confirm before Execute.

| Gate Level | When to Use | Command |
| ---------- | ----------- | ------- |
| Quick | After tasks with unit tests only | `bash -c 'set -a; . ./.env; set +a; export DATABASE_URL="${DATABASE_URL%/*}/jobrenix_spec_1223"; .venv/bin/python -m pytest tests/unit -vv -s'` |
| Full | After tasks with integration/route tests | `bash -c 'set -a; . ./.env; set +a; export DATABASE_URL="${DATABASE_URL%/*}/jobrenix_spec_1223"; .venv/bin/python -m pytest -q'` |
| Build | After phase completion or config/schema-only tasks | `bash -c 'set -a; . ./.env; set +a; export DATABASE_URL="${DATABASE_URL%/*}/jobrenix_spec_1223"; .venv/bin/python -m pytest -q; .venv/bin/python -m mypy; .venv/bin/python -m ruff check src tests'` |

---

## Execution Plan

Phases are ordered and run sequentially - each phase completes before the next begins, and tasks within a phase execute in order.

### Phase 1: Foundation (domain, migration, profile)

```
T1 -> T5
T1 -> T6
T2 -> T3
T5 -> T6
```

### Phase 2: Resume templates and export

```
T6 -> T7
T6 -> T8
T6 -> T9
T6 -> T10
T7 -> T10
T7 -> T11
T8 -> T11
T8 -> T12
T9 -> T11
T10 -> T11
T11 -> T12
```

### Phase 3: Real job analysis

```
T2 -> T13
T13 -> T14
T14 -> T15
T14 -> T16
T14 -> T17
T14 -> T19
T17 -> T18
```

### Phase 4: Origin, company and publication date

```
T2 -> T20
T13 -> T25
T17 -> T21
T20 -> T21
T20 -> T22
T20 -> T23
T20 -> T24
T20 -> T25
T25 -> T26
```

### Phase 5: UI and end-to-end verification

```
T12 -> T27
T26 -> T27
T27 -> T28
```

---

## Task Breakdown

### T1: Add GitHub and soft_skills to resume domain models

**What**: Add `github: str | None` to `Contact` and `soft_skills: list[str] = []` to `ResumeContent` in `src/domain/models.py`.
**Where**: `src/domain/models.py`
**Depends on**: None
**Reuses**: `Contact`, `ResumeContent` in `src/domain/models.py:116`
**Requirement**: CONT-01, CONT-08

**Done when**:

- [x] `Contact` exposes `github` with default `None`; `ResumeContent` exposes `soft_skills` with default `[]`
- [x] Unit tests for new fields and serialization added in `tests/unit/test_domain_schemas.py`
- [x] Quick gate passes and test count rises from 69 with no silent deletions

**Tests**: unit
**Gate**: quick

---

### T2: Add origin, date and analysis fields to Job and JobAnalysis

**What**: Replace `Job.published_at` computed_field with real fields `publisher`, `published_at`, `date_precision`, `apply_url`, and add `available`/`evidence` to `JobAnalysis`.
**Where**: `src/domain/models.py`
**Depends on**: None
**Reuses**: `Job` (`src/domain/models.py:93`), `JobAnalysis` (`src/services/job_analyzer.py`)
**Requirement**: ORIG-01

**Done when**:

- [x] `Job` distinguishes `company`, `publisher`, `source`, `published_at`, `date_precision`, `apply_url`
- [x] `JobAnalysis` carries `available: bool = True` and `evidence: dict[str, list[str]]`
- [x] Unit tests for defaults and model construction added in `tests/unit/test_domain_schemas.py`
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T3: Add additive idempotent migration to init_db

**What**: Extend `init_db` with `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` for new `jobs` and `profiles` columns, plus one-time backfill of `published_at` from `raw_metadata_json["posted_at"]` where parseable.
**Where**: `src/infra/db/migrations/init_db.py`
**Depends on**: T2
**Reuses**: `init_db` in `src/infra/db/migrations/init_db.py:10`, `Base.metadata.create_all`
**Requirement**: MIGR-01

**Done when**:

- [x] Running `init_db` twice on a database with pre-existing rows adds all columns and preserves rows
- [x] Integration test added in `tests/integration/test_db_health.py` verifying idempotence and preservation
- [x] Full gate passes with no silent test deletions

**Tests**: integration
**Gate**: full

---

### T4: Normalize imported resume text with NFKC

**What**: Apply `unicodedata.normalize("NFKC", ...)` to text extracted in `profile_import.extract_text`, converting ligatures such as `ﬁ` and `ﬀ`.
**Where**: `src/services/profile_import.py`
**Depends on**: None
**Reuses**: `extract_text` in `src/services/profile_import.py`
**Requirement**: CONT-03

**Done when**:

- [x] Ligatures `ﬁ`, `ﬀ`, `ﬂ`, `ﬃ` become plain sequences in extracted text
- [x] Unit test with a ligature-bearing sample added in `tests/unit/test_profile_import.py`
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T5: Send all projects and separate soft skills in generation

**What**: Remove the 2-project cap in `resume_generator`, populate `ResumeContent.soft_skills`, and include GitHub in the generation input.
**Where**: `src/services/resume_generator.py`
**Depends on**: T1
**Reuses**: `_profile_skills`, `_evidence_claims`, `build_llm` in `src/services/resume_generator.py`
**Requirement**: CONT-02, CONT-08

**Done when**:

- [x] All `profile.projects` are sent to the model (verified with 3+ projects)
- [x] `soft_skills` populated from the profile and kept separate from `skills`
- [x] Unit tests updated in `tests/unit/test_resume_generator.py`
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T6: Build shared ResumeViewModel

**What**: Create `ResumeViewModel` and `build_resume_view_model(draft, profile)` in `src/services/exporters/templates/model.py`, carrying name, phone, email, LinkedIn, GitHub, target role, summary, objective levels, experiences, projects, education, courses, skills, soft_skills and languages.
**Where**: `src/services/exporters/templates/model.py`
**Depends on**: T1, T5
**Reuses**: `ResumeDraft`, `CandidateProfile`, `ResumeContent`
**Requirement**: CONT-04, CONT-05, CONT-06, CONT-09, MIGR-02

**Done when**:

- [x] Model derives contact and GitHub from confirmed `CandidateProfile` and merges approved `ResumeContent`
- [x] `gaps` and `keywords` are absent from the view model
- [x] Unit tests covering full and minimal profiles added in `tests/unit/test_exporters.py`
  - Full profile: `tests/unit/test_exporters.py::test_resume_view_model_approved_content`
  - Minimal profile: `tests/unit/test_exporters.py::test_minimal_resume_view_model`
  - Version and levels: `tests/unit/test_exporters.py::test_view_model_limits_levels_and_contact_to_draft_version`
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T7: Implement DOCX template matching anexo 1

**What**: Create `render_docx(vm, path)` in `src/services/exporters/templates/docx_template.py` reproducing `anexo-1-curriculo-canva` (centered bold underlined name, Objetivo with bold levels, Formação/Cursos/Projetos/Habilidades/Idiomas/Interpessoais, Arial 11 pt, A4, 2 cm margins, single column, ≤2 pages).
**Where**: `src/services/exporters/templates/docx_template.py`
**Depends on**: T6
**Reuses**: `ResumeViewModel`, `python-docx`
**Requirement**: TMPL-01, TMPL-02, TMPL-03

**Done when**:

- [x] All sections from anexo 1 rendered; projects with GitHub links; `|` separators for technical skills and languages
- [x] Profiles with 0, 3 and 6 projects render without truncation and within 2 A4 pages
- [x] Unit tests added in `tests/unit/test_exporters.py` reading back the generated DOCX
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T8: Implement PDF template matching anexo 2

**What**: Create `render_pdf(vm, path)` in `src/services/exporters/templates/pdf_template.py` reproducing `anexo-2-modelo-word` (cream background, divider lines, three columns, 1.27 cm margins, Portuguese titles, "Idiomas" instead of "Hobbies", "Projetos" instead of "Experiência" when no experience, embedded Unicode TrueType font, A4, ≤2 pages prioritizing 1).
**Where**: `src/services/exporters/templates/pdf_template.py`
**Depends on**: T6
**Reuses**: `ResumeViewModel`, `fpdf2`
**Requirement**: TMPL-05, TMPL-06, TMPL-07, TMPL-08, CONT-07

**Done when**:

- [x] No `?` substitution for Unicode characters or en dash; font embedded via `add_font`
- [x] Profiles with/without experience and with 0, 3, 6 projects produce ≤2 A4 pages without truncation
- [x] Unit tests added in `tests/unit/test_exporters.py` asserting extracted PDF text and glyph coverage
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T9: Rewrite MD exporter from ResumeViewModel

**What**: Remove `Gaps (no evidence)` and `Keywords` blocks and render name, contact, projects, education, courses, languages and soft skills from `ResumeViewModel`.
**Where**: `src/services/exporters/md_exporter.py`
**Depends on**: T6
**Reuses**: `build_resume_view_model`
**Requirement**: CONT-04, CONT-05, CONT-06, CONT-09

**Done when**:

- [x] Output contains no `Gaps` or `Keywords` strings
- [x] Output contains name, phone, email, LinkedIn, GitHub, projects, education, courses, languages, soft skills when present
- [x] Unit test added in `tests/unit/test_exporters.py`
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T10: Rewrite DOCX exporter to delegate to template

**What**: Make `export_docx` call `render_docx(build_resume_view_model(draft, profile), path)`; keep signature and add `profile` parameter with backward-compatible default.
**Where**: `src/services/exporters/docx_exporter.py`
**Depends on**: T6, T7
**Reuses**: `render_docx`, `build_resume_view_model`
**Requirement**: TMPL-01, CONT-09

**Done when**:

- [x] `export_docx` emits anexo 1 layout with no `Gaps (no evidence)`
- [x] Unit test updated in `tests/unit/test_exporters.py`
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T11: Rewrite document_export to delegate and pass profile

**What**: Route `_render_markdown`, `_write_docx` and `_write_pdf` through `ResumeViewModel` and the new templates, passing `profile`, and remove Latin-1 encoding from `_write_pdf`.
**Where**: `src/services/document_export.py`
**Depends on**: T7, T8, T9, T10
**Reuses**: `export_document`, `md_exporter`, `docx_exporter`, `pdf_template`
**Requirement**: CONT-06, CONT-07, CONT-09, MIGR-02

**Done when**:

- [x] All three formats generated from the same approved draft version and profile
- [x] No `?` replacement in PDF and no internal labels in any format
- [x] Unit test updated in `tests/unit/test_document_export.py`
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T12: Serve real PDF in preview

**What**: In `render_export_preview`, return `path.read_bytes()` for `fmt == "pdf"`, and set `application/pdf` content type on the `/preview` route.
**Where**: `src/services/exporters/service.py`
**Depends on**: T8, T11
**Reuses**: `render_export_preview`, `export_approved_draft`
**Requirement**: TMPL-09, A-012

**Done when**:

- [x] Preview bytes equal the generated PDF file bytes and start with `%PDF`
- [x] `/preview?fmt=pdf` returns `Content-Type: application/pdf`
- [x] Unit test updated in `tests/unit/test_exporters.py` and integration check in `tests/integration/test_api_flow.py`
- [x] Full gate passes with no silent test deletions

**Tests**: integration
**Gate**: full

---

### T13: Create job analysis store

**What**: Create `src/services/job_analysis_store.py` with `get_or_analyze_job` reading/writing `Job.analysis_json`, invalidating when `description` changes.
**Where**: `src/services/job_analysis_store.py`
**Depends on**: T2
**Reuses**: `JobRepository.upsert`, `analyze_job`
**Requirement**: JOBD-09

**Done when**:

- [x] Repeated calls with unchanged description return the cached analysis without calling the LLM
- [x] Changed description triggers recomputation
- [x] Unit test added in `tests/unit/test_job_analyzer.py`
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T14: Make job analyzer evidence-based and Portuguese

**What**: Add deterministic heading extractor (`extract_from_headings`) for "Responsabilidades", "Requisitos", "Diferenciais", Portuguese-only LLM prompt with `source_excerpt` per item, and `available=False` / `responsibilities=[]` with "análise indisponível" when no provider or no evidence; never emit "Perform {cargo} responsibilities".
**Where**: `src/services/job_analyzer.py`
**Depends on**: T13
**Reuses**: `analyze_job`, `build_llm`, `_sanitize_untrusted_text`
**Requirement**: JOBD-01, JOBD-03, JOBD-04, JOBD-05

**Done when**:

- [x] No provider or no headings yields `available=False`, `responsibilities=[]`, no invented text
- [x] Structured description yields items with their original `source_excerpt`
- [x] Unit tests updated/extended in `tests/unit/test_job_analyzer.py`
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T15: Reuse cached analysis in draft flow

**What**: Update `draft_flow` to obtain `JobAnalysis` through `get_or_analyze_job` instead of calling `analyze_job` directly.
**Where**: `src/services/draft_flow.py`
**Depends on**: T14
**Reuses**: `get_or_analyze_job`
**Requirement**: JOBD-09

**Done when**:

- [x] Generating twice for the same job does not re-run analysis
- [x] Unit test added in `tests/unit/test_resume_generator.py`
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T16: Reuse cached analysis in /jobs/analyze route

**What**: Update `src/api/routes_jobs.py` `/jobs/analyze` to use `get_or_analyze_job` and expose `available` and `evidence` in the response.
**Where**: `src/api/routes_jobs.py`
**Depends on**: T14
**Reuses**: `get_or_analyze_job`
**Requirement**: JOBD-01, JOBD-09

**Done when**:

- [x] Response includes `available`, `evidence` and never a fabricated responsibility
- [x] Unit tests updated in `tests/unit/test_jobs_api.py`
- [x] Full gate passes with no silent test deletions

**Tests**: integration
**Gate**: full

---

### T17: Populate Job.requirements from analysis

**What**: Persist `requirements` extracted by the analyzer onto the `Job` record and expose it in job payloads.
**Where**: `src/services/job_normalizer.py`
**Depends on**: T14
**Reuses**: `normalize_job`, `extract_from_headings`
**Requirement**: JOBD-02

**Done when**:

- [x] `Job.requirements` is non-empty for structured descriptions and persisted through normalization
- [x] Unit test added in `tests/unit/test_job_normalizer_deduper.py`
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T18: Preserve SerpAPI job_highlights blocks

**What**: Store `job_highlights` responsibilities, qualifications and benefits in separate structured fields with line breaks intact, instead of flattening with `|`.
**Where**: `src/infra/sources/serpapi.py`
**Depends on**: T17
**Reuses**: SerpAPI adapter parsing
**Requirement**: JOBD-06

**Done when**:

- [x] `job_highlights` blocks are separated and newlines preserved
- [x] Unit test updated/extended in `tests/unit/test_job_adapters.py`
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T19: Flag Jooble partial descriptions

**What**: Mark Jooble jobs as `partial_description` and carry the original listing link in `raw_metadata`.
**Where**: `src/infra/sources/jooble.py`
**Depends on**: T14
**Reuses**: Jooble adapter parsing
**Requirement**: JOBD-07

**Done when**:

- [x] Jooble results include `partial_description: True` and `apply_url`/listing link
- [x] Unit test updated/extended in `tests/unit/test_job_adapters.py`
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T20: Create job origin extractor

**What**: Create `src/services/job_origin.py` with `extract_job_origin(result, collected_at)` and `extract_requirements(description)`, deriving `publisher`, `published_at`, `date_precision`, `apply_url` per source (SerpAPI relative dates, Jooble `updated`, Radar ISO validation, Tavily domain).
**Where**: `src/services/job_origin.py`
**Depends on**: T2
**Reuses**: `JobSourceResult`, `normalize_job`
**Requirement**: ORIG-02, ORIG-03, ORIG-04, ORIG-05, ORIG-06, ORIG-09

**Done when**:

- [x] Each source's publisher and date precision rules applied; invalid date yields `published_at=None`
- [x] SerpAPI `apply_options` prefers company-site link
- [x] Unit tests added in `tests/unit/test_job_origin.py` covering all four sources and invalid dates
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T21: Wire origin extractor into job normalizer

**What**: Call `extract_job_origin` and `extract_requirements` from `normalize_job`, keeping `company` as `None` when absent (never derived from domain).
**Where**: `src/services/job_normalizer.py`
**Depends on**: T20, T17
**Reuses**: `normalize_job`, `extract_job_origin`
**Requirement**: ORIG-01, ORIG-02, ORIG-03, ORIG-04, ORIG-05, ORIG-06, JOBD-02

**Done when**:

- [x] Normalized jobs carry `publisher`, `published_at`, `date_precision`, `apply_url`, `requirements`
- [x] Missing company yields `None`, not a domain-derived guess
- [x] Unit tests updated in `tests/unit/test_job_normalizer_deduper.py`
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T22: Carry apply_options and via through SerpAPI adapter

**What**: Pass `via`, `job_highlights` and full `apply_options` list in `JobSourceResult.raw_metadata` for `extract_job_origin`.
**Where**: `src/infra/sources/serpapi.py`
**Depends on**: T20
**Reuses**: SerpAPI adapter parsing
**Requirement**: ORIG-02, ORIG-09

**Done when**:

- [x] Multiple platforms and apply links are retained, company-site link preferred by `extract_job_origin`
- [x] Unit test updated in `tests/unit/test_job_adapters.py`
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T23: Fetch Radar detail on demand with activity evidence

**What**: Update Radar source so opening a job fetches its full detail regardless of list position, and active status requires evidence rather than blanket marking.
**Where**: `src/infra/sources/radar.py`
**Depends on**: T20
**Reuses**: `classify_job_status`, `extract_job_origin`
**Requirement**: JOBD-08, ORIG-04, ORIG-10

**Done when**:

- [x] Detail endpoint is called on demand for any Radar job, not only the first 10
- [x] No job marked active without activity evidence
- [x] Unit test updated/extended in `tests/unit/test_job_adapters.py`
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T24: Use Tavily link domain as publisher

**What**: Populate `publisher` from the Tavily result link domain and leave `published_at` unset when no date is available.
**Where**: `src/infra/sources/tavily.py`
**Depends on**: T20
**Reuses**: `extract_job_origin`
**Requirement**: ORIG-05

**Done when**:

- [x] Tavily result has `publisher` equal to link domain and `published_at=None` when undated
- [x] Unit test updated/extended in `tests/unit/test_job_adapters.py`
- [x] Quick gate passes with no silent test deletions

**Tests**: unit
**Gate**: quick

---

### T25: Preserve date, platforms, links and analysis in job_repo.upsert

**What**: Stop overwriting `published_at` with empty values, accumulate `sources`/`publishers`/`links` in `raw_metadata`, and persist `analysis_json`.
**Where**: `src/infra/repositories/job_repo.py`
**Depends on**: T20, T13
**Reuses**: `JobRepository.upsert`, `raw_metadata_json`
**Requirement**: ORIG-07, ORIG-08, ORIG-12

**Done when**:

- [x] Re-upsert with empty `posted_at` preserves previously saved `published_at`
- [x] Multiple platforms and links accumulate across upserts
- [x] `analysis_json` is saved and loaded
- [x] Integration test updated in `tests/integration/test_job_repo.py`
- [x] Full gate passes with no silent test deletions

**Tests**: integration
**Gate**: full

---

### T26: Build job card origin phrase in API

**What**: Add a presentation helper in `src/api/routes_jobs.py` producing "empresa · publicada no <publisher> há cerca de N dias · encontrada via <source>" or "empresa não informada" / "não informada" when fields are absent, respecting `date_precision` (`updated` → "atualizada em").
**Where**: `src/api/routes_jobs.py`
**Depends on**: T25
**Reuses**: `_published_at`, `job_reference`
**Requirement**: ORIG-06, ORIG-10, ORIG-11, ORIG-12

**Done when**:

- [x] Phrase includes company, publisher, date precision and source; absent company yields "empresa não informada"
- [x] No active claim without evidence for Radar jobs
- [x] Unit tests updated in `tests/unit/test_jobs_api.py`
- [x] Full gate passes with no silent test deletions

**Tests**: integration
**Gate**: full

---

### T27: Update UI for origin phrase, ATS hint and PDF preview

**What**: Render the API's origin phrase on job cards, show the DOCX-ATS recommendation, and display the real PDF preview via `<iframe>` when `fmt=pdf`.
**Where**: `ui/app.js`
**Depends on**: T12, T26
**Reuses**: `preview()` in `ui/app.js:346`, existing card renderer
**Requirement**: TMPL-04, TMPL-09, ORIG-11

**Done when**:

- [x] Card shows the origin phrase from the API; no client-side derivation of company/publisher/date
- [x] DOCX ATS recommendation visible; PDF preview renders the real PDF bytes
- [x] Integration test updated in `tests/integration/test_ui_smoke.py`
- [x] Full gate passes with no silent test deletions

**Tests**: integration
**Gate**: full

---

### T28: Add end-to-end feature verification suite

**What**: Add `tests/integration/test_resume_template_job_data.py` covering the six spec Independent Tests and edge cases 1-6.
**Where**: `tests/integration/test_resume_template_job_data.py`
**Depends on**: T27
**Reuses**: fixtures from `tests/integration/conftest.py`, `captures/` references
**Requirement**: CONT-01..CONT-09, TMPL-01..TMPL-09, JOBD-01..JOBD-09, ORIG-01..ORIG-12, MIGR-01..MIGR-03

**Done when**:

- [x] Six Independent Tests and six edge cases asserted against real generated MD/DOCX/PDF and persisted jobs
- [x] Build gate passes (`pytest`, `mypy`, `ruff`) with no silent test deletions
- [x] Visual adaptations confirmed by the user: text links, actual seniorities and projects alongside experience. Final rendered examples reviewed by the author.

**Tests**: integration
**Gate**: build

---

## Checks

**Run unit**: `bash -c 'set -a && . ./.env && set +a && export DATABASE_URL="${DATABASE_URL%/*}/jobrenix_spec_1223" && .venv/bin/python -m pytest tests/unit -vv -s'`
**Run integration**: `bash -c 'set -a && . ./.env && set +a && export DATABASE_URL="${DATABASE_URL%/*}/jobrenix_spec_1223" && .venv/bin/python -m pytest tests/integration -vv -s'`

**C1** - `ResumeContent` provides `full_name`, `phone`, `email`, `linkedin`, `github` and `soft_skills` (CONT-01, AC 1)
Proof: run unit | tests/unit/test_domain_schemas.py::test_resume_contact_roundtrip PASSED

**C2** - Generation sends all `profile.projects`, not just 2 (CONT-02, AC 2)
Proof: run unit | tests/unit/test_resume_generator.py::test_profile_extraction_and_grounded_generation PASSED

**C3** - Imported text is NFKC-normalized, converting `ﬁ` and `ﬀ` (CONT-03, AC 3)
Proof: run unit | tests/unit/test_profile_import.py::test_normalizes_ligatures PASSED

**C4** - MD, PDF and DOCX include name, phone, email, LinkedIn and GitHub when present (CONT-04, AC 4)
Proof: run unit | tests/unit/test_document_export.py::test_export_includes_full_contact PASSED

**C5** - MD, PDF and DOCX include projects, education, courses and languages (CONT-05, AC 5)
Proof: run unit | tests/unit/test_exporters.py::test_all_formats_include_projects_education_courses_languages PASSED

**C6** - No `gaps`, `keywords` or internal labels in MD, PDF or DOCX (CONT-06, AC 6)
Proof: run unit | tests/unit/test_exporters.py::test_no_gaps_or_keywords_in_exports PASSED

**C7** - PDF uses a Unicode TrueType font and preserves non-Latin-1 characters and en dash without `?` (CONT-07, AC 7)
Proof: run unit | tests/unit/test_exporters.py::test_pdf_unicode_no_question_marks PASSED

**C8** - `soft_skills` remain separate from `skills` (CONT-08, AC 8)
Proof: run unit | tests/unit/test_resume_generator.py::test_profile_extraction_and_grounded_generation PASSED

**C9** - All three formats are generated from the same approved draft content and version (CONT-09, AC 9)
Proof: run unit | tests/unit/test_exporters.py::test_export_approved_draft_creates_three_formats_same_version PASSED

**C10** - DOCX matches `anexo-1-curriculo-canva` layout (TMPL-01, AC 1)
Proof: run unit | tests/unit/test_exporters.py::test_docx_matches_anexo1_layout PASSED

**C11** - DOCX is A4, 2 cm margins, 11 pt, single column, ≤2 pages (TMPL-02, AC 2)
Proof: run unit | tests/unit/test_exporters.py::test_docx_a4_two_pages_max PASSED

**C12** - DOCX renders 0, 3 and 6 projects without truncation and within 2 pages (TMPL-03, AC 3)
Proof: run unit | tests/unit/test_exporters.py::test_docx_project_counts_0_3_6 PASSED

**C13** - UI recommends DOCX for ATS submissions (TMPL-04, AC 4)
Proof: run integration | tests/integration/test_ui_smoke.py::test_ui_recommends_docx_for_ats PASSED

**C14** - PDF matches `anexo-2-modelo-word` layout with Portuguese titles and "Idiomas" (TMPL-05, AC 1)
Proof: run unit | tests/unit/test_exporters.py::test_pdf_matches_anexo2_layout PASSED

**C15** - PDF shows "Projetos" instead of "Experiência" when there is no work experience (TMPL-06, AC 2)
Proof: run unit | tests/unit/test_exporters.py::test_pdf_projects_instead_of_experience PASSED

**C16** - PDF uses Libre Franklin, A4, ≤2 pages prioritizing 1 (TMPL-07, AC 3)
Proof: run unit | tests/unit/test_exporters.py::test_pdf_font_a4_two_pages_max PASSED

**C17** - PDF renders 0, 3 and 6 projects without truncation and within 2 pages (TMPL-08, AC 4)
Proof: run unit | tests/unit/test_exporters.py::test_pdf_project_counts_0_3_6 PASSED

**C18** - Preview displays the real generated PDF file, not a redrawn text image (TMPL-09, AC 5)
Proof: run integration | tests/integration/test_api_flow.py::test_preview_returns_real_pdf PASSED

**C19** - No Groq key or failed call yields `responsibilities: []`, "análise indisponível" and no generic text (JOBD-01, AC 1)
Proof: run unit | tests/unit/test_job_analyzer.py::test_analysis_unavailable_no_fabrication PASSED

**C20** - Analysis extracts and persists `requirements` on the job (JOBD-02, AC 2)
Proof: run unit | tests/unit/test_job_normalizer_deduper.py::test_normalize_populates_requirements PASSED

**C21** - Heading extractor works without AI and marks missing fields "não informado" (JOBD-03, AC 3)
Proof: run unit | tests/unit/test_job_analyzer.py::test_extract_from_headings_without_llm PASSED

**C22** - LLM prompt requests Portuguese output, only text-present items and each item's source excerpt (JOBD-04, AC 4)
Proof: run unit | tests/unit/test_job_analyzer.py::test_llm_prompt_portuguese_with_excerpts PASSED

**C23** - No displayed responsibility or requirement is absent from the original description (JOBD-05, AC 5)
Proof: run unit | tests/unit/test_job_analyzer.py::test_all_items_have_source_excerpt PASSED

**C24** - SerpAPI `job_highlights` stored in separate fields without `|` flattening or lost line breaks (JOBD-06, AC 6)
Proof: run unit | tests/unit/test_job_adapters.py::test_serpapi_job_highlights_structured PASSED

**C25** - Jooble jobs marked "descrição parcial" with listing link (JOBD-07, AC 7)
Proof: run unit | tests/unit/test_job_adapters.py::test_jooble_partial_description PASSED

**C26** - Radar full detail fetched on demand for any job, not limited to first 10 (JOBD-08, AC 8)
Proof: run unit | tests/unit/test_job_adapters.py::test_radar_detail_on_demand PASSED

**C27** - Saved analysis reused across clicks and generations, recomputed only when description changes (JOBD-09, AC 9)
Proof: run unit | tests/unit/test_job_analyzer.py::test_analysis_cached_until_description_changes PASSED

**C28** - `Job` distinguishes `company`, `publisher`, `source`, `published_at`, `date_precision` and `apply_url` (ORIG-01, AC 1)
Proof: run unit | tests/unit/test_domain_schemas.py::test_job_origin_and_analysis PASSED

**C29** - SerpAPI extracts publisher from `via`/`apply_options` and converts relative dates as `approximate` (ORIG-02, AC 2)
Proof: run unit | tests/unit/test_job_origin.py::test_serpapi_origin_relative_date PASSED

**C30** - Jooble extracts `source_site` and labels `updated` as "atualizada em" with `date_precision=updated` (ORIG-03, AC 3)
Proof: run unit | tests/unit/test_job_origin.py::test_jooble_origin_updated PASSED

**C31** - Radar validates `published_at` format and separates publication from capture date (ORIG-04, AC 4)
Proof: run unit | tests/unit/test_job_origin.py::test_radar_origin_validates_date PASSED

**C32** - Tavily uses link domain as publisher and shows "não informada" when no date (ORIG-05, AC 5)
Proof: run unit | tests/unit/test_job_origin.py::test_tavily_origin_domain_no_date PASSED

**C33** - Missing company displays "empresa não informada" and is never derived from domain (ORIG-06, AC 6)
Proof: run integration | tests/integration/test_resume_template_job_data.py::test_missing_company_not_inferred PASSED

**C34** - `job_repo.upsert` does not erase a saved `published_at` with an empty value (ORIG-07, AC 7)
Proof: run integration | tests/integration/test_job_repo.py::test_upsert_preserves_published_at PASSED

**C35** - All platforms and links are preserved across upserts (ORIG-08, AC 8)
Proof: run integration | tests/integration/test_job_repo.py::test_upsert_accumulates_platforms_and_links PASSED

**C36** - SerpAPI `apply_options` prefers the company-site link (ORIG-09, AC 9)
Proof: run unit | tests/unit/test_job_origin.py::test_serpapi_prefers_company_site_link PASSED

**C37** - No Radar job is marked active without activity evidence (ORIG-10, AC 10)
Proof: run unit | tests/unit/test_job_adapters.py::test_radar_not_active_without_evidence PASSED

**C38** - Job card phrase shows company, publisher, date precision and source in one sentence (ORIG-11, AC 11)
Proof: run integration | tests/integration/test_resume_template_job_data.py::test_job_card_origin_phrase PASSED

**C39** - Re-encountering a saved job keeps its publication date (ORIG-12, AC 12)
Proof: run integration | tests/integration/test_resume_template_job_data.py::test_search_keeps_saved_publication_date PASSED

**C40** - Additive idempotent migration adds columns and preserves existing rows (MIGR-01, AC 1)
Proof: run integration | tests/integration/test_db_health.py::test_legacy_job_backfill PASSED

**C41** - Single `ResumeViewModel` in `services/exporters/templates/` consumed by MD, DOCX and PDF (MIGR-02, AC 2)
Proof: run unit | tests/unit/test_exporters.py::test_all_exporters_share_view_model PASSED

**C42** - No proprietary model files or personal resumes versioned in the repository (MIGR-03, AC 3)
Proof: run integration | tests/integration/test_resume_template_job_data.py::test_no_proprietary_fonts_or_personal_resumes_committed PASSED

**C43** - Edge case: no AI provider and no recognized headings yields "análise indisponível" and "não informado" (Edge 1)
Proof: run unit | tests/unit/test_job_analyzer.py::test_analysis_unavailable_no_fabrication PASSED

**C44** - Edge case: 0 projects omits the "Projetos" section without an empty marker (Edge 2)
Proof: run unit | tests/unit/test_exporters.py::test_edge_zero_projects_omits_section PASSED

**C45** - Edge case: changed description recomputes saved analysis (Edge 3)
Proof: run unit | tests/unit/test_job_analyzer.py::test_analysis_cached_until_description_changes PASSED

**C46** - Edge case: missing Unicode glyph falls back to broad-coverage TrueType font instead of `?` (Edge 4)
Proof: run unit | tests/unit/test_exporters.py::test_pdf_unicode_no_question_marks PASSED

**C47** - Edge case: content exceeding 2 A4 pages is fitted by spacing/breaks without truncation (Edge 5)
Proof: run unit | tests/unit/test_exporters.py::test_pdf_project_counts_0_3_6 PASSED

**C48** - Edge case: invalid source `published_at` shows "não informada" and does not overwrite a valid saved date (Edge 6)
Proof: run integration | tests/integration/test_job_repo.py::test_upsert_invalid_date_preserves_valid PASSED

---

## Handoff

The feature's live state, written as it happens - a compaction gives no warning.

**Settled mid-build:** none
**Dispatched:** T1–T6, execução aprovada por lotes; T1–T6 returned; T7–T12 dispatched; T7–T12 returned; T13–T19 dispatched; T13–T19 returned; T20–T28 dispatched; T20–T28 returned; Verifier and screens dispatched at 6952257; jobs-fix dispatched
**Walked:** Chromium em 390 e 1280 px (tests/ui-flow.cjs). Fluxo local com /tmp/jobrenix-templates-1223/walk.py, Jooble simulado, API real e banco isolado. Perfil → selecionar input.docx → confirmar → buscar Python em Jooble → conferir requisitos e origem → gerar com 3 projetos → aprovar → baixar os três formatos. PDF idêntico à prévia. Conteúdo, limites de páginas, datas e migração verificados nos testes. Os anexos são documentos, renderizados com PYTHONPATH=.:src .venv/bin/python /tmp/jobrenix-templates-1223/render.py via LibreOffice e Poppler em captures/*.running.png.

---

## Phase Execution Map

Visual representation of task ordering. Phases run in sequence, and tasks within a phase run in order:

```
Phase 1 → Phase 2 → Phase 3 → Phase 4 → Phase 5

Phase 1:  T1, T2, T3, T4, T5, T6
Phase 2:  T7, T8, T9, T10, T11, T12
Phase 3:  T13, T14, T15, T16, T17, T18, T19
Phase 4:  T20, T21, T22, T23, T24, T25, T26
Phase 5:  T27, T28
```

Execution is strictly sequential - there is no intra-phase parallelism. A single agent (or batch worker) works one task at a time, in order.

**How phase-based execution works:**

At Execute, the agent counts total tasks and packs phases into **task-budgeted batches** (~7 tasks per worker, whole phases - the benchmarked sweet spot is ~20 tasks → ~3 workers). A **phase** is the semantic/dependency unit; a **batch** is one or more *consecutive whole phases* assigned to one worker. The cut only ever lands on a phase boundary - a phase is never split across workers. When packing yields more than one batch (> ~8 tasks), the agent offers to dispatch batch sub-agents. Batches run sequentially: each worker executes ALL its tasks in order, then reports a compact summary before the next batch starts. This right-sizes the worker count by workload instead of by phase count (one-per-phase is too fragmented; expensive and slow). See [sub-agents.md](sub-agents.md) for the full model - packing algorithm, offer-then-confirm, worker payload, compact summary contract, failure handling, and context sizing guidance.

When the whole feature fits a single batch (≤ ~8 tasks), execution happens inline in the main window with no sub-agents spawned.

**The orchestrating agent's role during Execute:**
1. Count total tasks and pack phases into ~7-task batches - offer batch sub-agents if that yields more than one batch and the user accepts
2. Dispatch the next batch (to a worker, or execute inline), written on the Handoff's `**Dispatched:**` line first
3. Receive the compact batch summary
4. Update tasks.md with results
5. If the batch summary shows all tasks complete: proceed to the next batch
6. If a task failed: decide fix/escalate before dispatching the next batch

---

## Task Granularity Check

| Task | Scope | Status |
| ---- | ----- | ------ |
| T1-T6, T13-T15, T20-T21, T27-T28 | 1 file / 1 function | ✅ Granular |
| T7-T12, T16-T19, T22-T26 | 1 file modify/create | ✅ Granular |

## Diagram-Definition Cross-Check

Every intra-phase arrow in `Execution Plan` matches a `Depends on` in the target task; cross-phase dependencies point backward only (T3→T2, T7/T8/T9/T10→T6, T12→T11, T13→T2, T21→T17, T25→T13, T27→T12/T26).

## Test Co-location Validation

Every task's `Tests` field matches the Test Coverage Matrix for its code layer; no test deferral (`Tests: none` unused).
