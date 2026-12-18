# AI Career Agent MVP Tasks

## Execution Protocol (MANDATORY -- do not skip)

Implement these tasks with the `tlc-spec-driven` skill: **activate it by name and follow its Execute flow and Critical Rules.** Do not search for skill files by filesystem path. The skill is the source of truth for the full flow (per-task cycle, sub-agent delegation, the walk, check_proofs, the Verifier and the screens sub-agent).

**If the skill cannot be activated, STOP and tell the user - do not proceed without it.**

---

**Design**: `.specs/features/ai-career-agent-mvp/design.md`
**Status**: Approved
**Approved**: 2026-12-17 - user: "Specs aprovadas, a partir daqui comece a executar as tasks, bora"
**Build**: `.venv/bin/python -m ruff check . && .venv/bin/python -m mypy src && .venv/bin/python -m pytest -q`

---

## Test Coverage Matrix

> Generated from spec (`.specs/features/ai-career-agent-mvp/spec.md`) and design; no existing code/tests found. Guidelines found: none - strong defaults applied. Stack padrão proposto (confirmar na aprovação): Python 3.12 + FastAPI + Pydantic + LangGraph + pytest + ruff + mypy.

| Code Layer | Required Test Type | Coverage Expectation | Location Pattern | Run Command |
| --- | --- | --- | --- | --- |
| Domain/service (profile, normalize, dedupe, matching, validator, exporters) | unit | All branches; 1:1 to spec ACs; every listed edge case has a test | `tests/unit/test_*.py` | `.venv/bin/python -m pytest tests/unit -vv` |
| Repository/DB/checkpoints (Postgres/pgvector) | integration | Key query paths + error/constraint/idempotency paths | `tests/integration/test_*.py` | `.venv/bin/python -m pytest tests/integration -vv` |
| API/workflow local (FastAPI routes, graph resume) | integration | All routes/flows in scope: happy + edge + error paths | `tests/integration/test_api_*.py` | `.venv/bin/python -m pytest tests/integration -vv` |
| UI estática mínima | none | Manual smoke in walk; API carries behavior tests | - | build gate only |
| Config/entity/schema | none | - (build gate only) | - | build gate only |

## Gate Check Commands

> Generated from proposed Python stack - confirm before Execute.

| Gate Level | When to Use | Command |
| --- | --- | --- |
| Quick | After tasks with unit tests only | `.venv/bin/python -m pytest tests/unit -vv` |
| Full | After tasks with integration/DB/API tests | `.venv/bin/python -m pytest tests/unit tests/integration -vv` |
| Build | After phase completion or config/schema-only tasks | `.venv/bin/python -m ruff check . && .venv/bin/python -m mypy src && .venv/bin/python -m pytest -q` |

---

## Execution Plan

Phases are ordered and run sequentially - each phase completes before the next begins, and tasks within a phase execute in order.

### Phase 1: Foundation
```
T1 → T2 → T3 → T4 → T5
```

### Phase 2: Profile & Master Resume
```
T6 → T7 → T8 → T9
```

### Phase 3: Job Search & Analysis
```
T10 → T11 → T12 → T13 → T14
```

### Phase 4: Matching, RAG & Generation
```
T15 → T16 → T17 → T18
```

### Phase 5: Validation, Export & Workflow
```
T19 → T20 → T21 → T22
```

### Phase 6: API/UI & Audit
```
T23 → T24 → T25
```

## Task Breakdown

### Phase 1: Foundation

### T1: Criar scaffold do projeto Python local
**Depends on**: none
**Where**: `pyproject.toml`
**Files**: `pyproject.toml`, `src/__init__.py`, `src/core/__init__.py`, `tests/__init__.py`, `.env.example`, `.gitignore`
**Do**: Definir projeto Python 3.12, dependências base (fastapi, uvicorn, pydantic, pydantic-settings, langgraph, httpx, sqlalchemy, psycopg, pgvector, pytest, ruff, mypy), layout `src/` e `tests/`. Incluir config de ruff/mypy/pytest.
**Tests**: none (scaffold/config)
**Done when**: projeto instala e comandos de build executam em árvore vazia.
**Verify**: `.venv/bin/python -m ruff check . && .venv/bin/python -m pytest -q`
**Gate**: Build
**Commit**: `chore: scaffold local python project`
- _Requirements: NFR-005, A-004_
- _Design: Tech Decisions_

### T2: Implementar config e workspace seguro
**Depends on**: T1
**Where**: `src/core/workspace.py`
**Files**: `src/core/config.py`, `src/core/workspace.py`, `tests/unit/test_workspace.py`
**Do**: `load_settings()` com env local; `resolve_workspace()` e `enforce_workspace_path()` bloqueando traversal/saída da raiz; diretórios padrão para uploads/exports/data/logs.
**Tests**: unit para caminho válido, traversal (`../`), symlink/absoluto fora da raiz, raiz padrão.
**Done when**: paths fora do workspace são rejeitados; paths válidos resolvem dentro da raiz.
**Verify**: `.venv/bin/python -m pytest tests/unit/test_workspace.py -vv`
**Gate**: Quick
**Commit**: `feat: add local workspace path enforcement`
- _Requirements: FR-001, FR-002, NFR-001_
- _Design: Workspace & Config_

### T3: Definir schemas de domínio Pydantic
**Depends on**: T2
**Where**: `src/domain/models.py`
**Files**: `src/domain/models.py`, `src/domain/enums.py`, `tests/unit/test_domain_schemas.py`
**Do**: Modelos para profile/evidence/job/match/draft/export/application/tool execution/skill execution; enums de status (`JobVerificationStatus`, `ApplicationStatus`, `ValidationStatus`); validações de campos obrigatórios.
**Tests**: unit para schema válido, campo obrigatório ausente, status inválido, evidência sem origem.
**Done when**: payloads válidos passam; payloads inválidos falham com ValidationError.
**Verify**: `.venv/bin/python -m pytest tests/unit/test_domain_schemas.py -vv`
**Gate**: Quick
**Commit**: `feat: add domain schemas`
- _Requirements: FR-003, FR-006, FR-009, FR-014_
- _Design: Domain Schemas, Data Models_

### T4: Criar docker-compose de Postgres+pgvector local
**Depends on**: T3
**Where**: `docker-compose.yml`
**Files**: `docker-compose.yml`, `src/infra/db/session.py`, `tests/integration/test_db_health.py`
**Do**: Serviço `postgres` com pgvector, volume local, porta local bindada em localhost, healthcheck; helper de sessão/conexão por env.
**Tests**: integration smoke de conexão e extensão pgvector disponível.
**Done when**: DB sobe localmente e teste de conexão/pgvector passa.
**Verify**: `.venv/bin/python -m pytest tests/integration/test_db_health.py -vv`
**Gate**: Full
**Commit**: `chore: add local postgres pgvector compose`
- _Requirements: A-004, NFR-009_
- _Design: Persistence Layer_

### T5: Criar migrations/tabelas base e repositório de auditoria
**Depends on**: T4
**Where**: `src/infra/db/models.py`
**Files**: `src/infra/db/models.py`, `src/infra/db/migrations/`, `src/infra/repositories/audit_repo.py`, `tests/integration/test_audit_repo.py`
**Do**: Tabelas mínimas (workspace/profile/evidence/job/draft/export/application/tool_execution/skill_execution/checkpoints/audit); audit repo grava ação/ator local/versão/fontes/tools sem payload sensível.
**Tests**: integration para persistir/ler auditoria sanitizada e rejeitar campo sensível não permitido.
**Done when**: migration aplica e registro de auditoria persiste sem PII proibida.
**Verify**: `.venv/bin/python -m pytest tests/integration/test_audit_repo.py -vv`
**Gate**: Full
**Commit**: `feat: add base persistence and audit repository`
- _Requirements: FR-012, FR-014, NFR-001, NFR-004_
- _Design: Persistence Layer_

### Phase 2: Profile & Master Resume

### T6: Implementar parser/importador de currículo com validação de arquivo
**Depends on**: T5
**Where**: `src/services/profile_import.py`
**Files**: `src/services/profile_import.py`, `tests/unit/test_profile_import.py`
**Do**: Validar extensão/MIME/tamanho (default 10MB configurável); extrair texto de PDF/DOCX; retornar erro claro para inválidos/malformados; nunca gravar fora do workspace.
**Tests**: unit para PDF válido, DOCX válido, tipo inválido, MIME inválido, acima do limite, malformado.
**Done when**: apenas arquivos válidos são aceitos; inválidos retornam erro e nenhum dado parcial é salvo.
**Verify**: `.venv/bin/python -m pytest tests/unit/test_profile_import.py -vv`
**Gate**: Quick
**Commit**: `feat: validate and import resume files`
- _Requirements: FR-002, P1-AC2, P1-AC11_
- _Design: Workspace & Config_

### T7: Implementar extração estruturada de perfil sem invenção
**Depends on**: T6
**Where**: `src/services/profile_extractor.py`
**Files**: `src/services/profile_extractor.py`, `tests/unit/test_profile_extractor.py`
**Do**: Mapear texto extraído para `CandidateProfile`; campos ausentes ficam `None`/lista vazia; normalizar seções básicas; sinalizar baixa confiança sem inventar.
**Tests**: unit com fixture de currículo incompleto garantindo campos ausentes não preenchidos; fixture completa mapeada.
**Done when**: saída segue schema e não cria campos/datas/habilidades inexistentes.
**Verify**: `.venv/bin/python -m pytest tests/unit/test_profile_extractor.py -vv`
**Gate**: Quick
**Commit**: `feat: extract structured candidate profile`
- _Requirements: FR-003, P1-AC3, P1-AC4_
- _Design: Domain Schemas_

### T8: Implementar repositório/versionamento de Master Resume e evidências
**Depends on**: T7
**Where**: `src/infra/repositories/profile_repo.py`
**Files**: `src/infra/repositories/profile_repo.py`, `tests/integration/test_profile_repo.py`
**Do**: Salvar perfil confirmado como nova versão imutável; salvar evidências com origem/referência/verificação; leitura por versão; impedir overwrite implícito.
**Tests**: integration para criar v1/v2, confirmar versão ativa, evidência com origem obrigatória, isolamento por workspace.
**Done when**: confirmação cria versão; versões anteriores permanecem intactas.
**Verify**: `.venv/bin/python -m pytest tests/integration/test_profile_repo.py -vv`
**Gate**: Full
**Commit**: `feat: persist versioned master resume`
- _Requirements: FR-001, FR-003, FR-004, P1-AC1, P1-AC5, P1-AC6, P1-AC8_
- _Design: Persistence Layer_

### T9: Implementar serviço de exclusão local de dados do workspace
**Depends on**: T8
**Where**: `src/services/data_deletion.py`
**Files**: `src/services/data_deletion.py`, `tests/integration/test_data_deletion.py`
**Do**: Excluir perfil, evidências, drafts, exports, jobs salvos e arquivos do workspace; registrar auditoria sanitizada; manter operação idempotente.
**Tests**: integration para exclusão completa e reexecução sem erro.
**Done when**: dados e arquivos do workspace somem; reexecução não falha.
**Verify**: `.venv/bin/python -m pytest tests/integration/test_data_deletion.py -vv`
**Gate**: Full
**Commit**: `feat: add local workspace data deletion`
- _Requirements: FR-013, P1-AC10_
- _Design: Workspace & Config_

### Phase 3: Job Search & Analysis

### T10: Implementar interface base de JobSource e registro de ToolExecution
**Depends on**: T5
**Where**: `src/infra/sources/base.py`
**Files**: `src/infra/sources/base.py`, `src/infra/repositories/tool_execution_repo.py`, `tests/unit/test_source_base.py`
**Do**: Contrato `JobSource.search()`; normalizar erros/timeouts; registrar ToolExecution sanitizada (sem segredos/PII).
**Tests**: unit para timeout, erro de auth/config, schema inválido e redaction de parâmetros sensíveis.
**Done when**: falhas de source viram resultado controlado e log sanitizado.
**Verify**: `.venv/bin/python -m pytest tests/unit/test_source_base.py -vv`
**Gate**: Quick
**Commit**: `feat: add job source base contract`
- _Requirements: FR-005, FR-012, NFR-003, NFR-004_
- _Design: Job Source Adapters_

### T11: Implementar adapters Tavily, Bright Data e Radar de Empregos
**Depends on**: T10
**Where**: `src/infra/sources/tavily.py`
**Files**: `src/infra/sources/tavily.py`, `src/infra/sources/brightdata.py`, `src/infra/sources/radar.py`, `tests/unit/test_job_adapters.py`
**Do**: Implementar os 3 adapters com config independente; Radar schema configurável; enviar apenas filtros profissionais; marcar indisponível sem credencial.
**Tests**: unit com HTTP mock para sucesso, ausência de credencial, resposta inválida e garantia de payload sem PII.
**Done when**: cada adapter retorna `JobSourceResult` normalizado ou erro controlado.
**Verify**: `.venv/bin/python -m pytest tests/unit/test_job_adapters.py -vv`
**Gate**: Quick
**Commit**: `feat: add job search adapters`
- _Requirements: FR-005, P2-AC1, P2-AC2, P2-AC7, P2-AC9_
- _Design: Job Source Adapters_

### T12: Implementar normalizador e deduplicador de vagas
**Depends on**: T11
**Where**: `src/services/job_normalizer.py`
**Files**: `src/services/job_normalizer.py`, `src/services/job_deduper.py`, `tests/unit/test_job_normalizer_deduper.py`
**Do**: Normalizar campos comuns; calcular `dedupe_key`; consolidar duplicatas preservando fontes associadas e proveniência.
**Tests**: unit para normalização, dedupe por URL, dedupe por empresa+titulo+sinais, conflito preservando fontes.
**Done when**: resultados de fontes distintas viram Jobs deduplicados sem perder origem.
**Verify**: `.venv/bin/python -m pytest tests/unit/test_job_normalizer_deduper.py -vv`
**Gate**: Quick
**Commit**: `feat: normalize and dedupe jobs`
- _Requirements: FR-006, P2-AC3, P2-AC4_
- _Design: Job Normalizer/Deduper/Analyzer_

### T13: Implementar classificador de verificação e Job Analyzer estruturado
**Depends on**: T12
**Where**: `src/services/job_analyzer.py`
**Files**: `src/services/job_verification.py`, `src/services/job_analyzer.py`, `tests/unit/test_job_analyzer.py`
**Do**: Marcar `active/expired/unverified` por evidência de datas/fonte; extrair JobAnalysis via LLM com schema Pydantic; tratar conteúdo externo como dado.
**Tests**: unit para vaga sem evidência => unverified, vaga expirada, saída de schema inválida rejeitada, prompt injection ignorada no parsing.
**Done when**: análise retorna schema válido e estado de verificação correto.
**Verify**: `.venv/bin/python -m pytest tests/unit/test_job_analyzer.py -vv`
**Gate**: Quick
**Commit**: `feat: analyze jobs with verification status`
- _Requirements: FR-006, FR-007, P2-AC5, P2-AC6, P2-AC8_
- _Design: Job Normalizer/Deduper/Analyzer_

### T14: Implementar repositório de vagas com idempotência
**Depends on**: T13
**Where**: `src/infra/repositories/job_repo.py`
**Files**: `src/infra/repositories/job_repo.py`, `tests/integration/test_job_repo.py`
**Do**: Upsert por `dedupe_key`; preservar fontes; filtros/ordenação/paginação no repositório/API layer.
**Tests**: integration para reexecução sem duplicata, merge de fontes, filtro por status/fonte.
**Done when**: reprocessar mesmos resultados não cria duplicatas.
**Verify**: `.venv/bin/python -m pytest tests/integration/test_job_repo.py -vv`
**Gate**: Full
**Commit**: `feat: persist deduped jobs idempotently`
- _Requirements: FR-006, FR-012, P2-AC4, P5-AC4_
- _Design: Persistence Layer_

### Phase 4: Matching, RAG & Generation

### T15: Implementar matching engine explicável com config local
**Depends on**: T8
**Where**: `src/services/matching.py`
**Files**: `src/services/matching.py`, `config/matching.yaml`, `tests/unit/test_matching.py`
**Do**: Carregar pesos/limiares de config; comparar requisitos x evidências; produzir correspondências, lacunas e justificativas; proibir campo/label de probabilidade de contratação.
**Tests**: unit para match parcial, requisito sem evidência vira lacuna, score/resultado sem probabilidade, config carregada.
**Done when**: avaliação é rastreável e configurada por sistema.
**Verify**: `.venv/bin/python -m pytest tests/unit/test_matching.py -vv`
**Gate**: Quick
**Commit**: `feat: add explainable job matching`
- _Requirements: FR-008, P3-AC1, P3-AC2, P3-AC3, P3-AC5_
- _Design: Matching Engine_

### T16: Implementar Candidate RAG local com pgvector
**Depends on**: T15
**Where**: `src/services/rag.py`
**Files**: `src/services/rag.py`, `src/infra/embeddings/provider.py`, `tests/integration/test_rag.py`
**Do**: Indexar evidências/profile version; recuperar top-k snippets relevantes por vaga; limitar ao workspace.
**Tests**: integration para recuperar snippets relevantes e não vazar dados de outro workspace.
**Done when**: retrieval retorna apenas evidências do workspace/perfil alvo.
**Verify**: `.venv/bin/python -m pytest tests/integration/test_rag.py -vv`
**Gate**: Full
**Commit**: `feat: add local candidate rag retrieval`
- _Requirements: FR-008, P3-AC4, NFR-001_
- _Design: Candidate RAG_

### T17: Implementar loader/versionamento da skill career_resume_optimizer
**Depends on**: T16
**Where**: `src/services/skill_loader.py`
**Files**: `skills/career_resume_optimizer/SKILL.md`, `src/services/skill_loader.py`, `tests/unit/test_skill_loader.py`
**Do**: Criar arquivo de skill versionado com atribuição/licença e regras; loader calcula hash/versão e injeta referência no draft.
**Tests**: unit para carregar skill, hash estável, metadados de licença/atribuição presentes.
**Done when**: geração pode referenciar skill por nome+hash.
**Verify**: `.venv/bin/python -m pytest tests/unit/test_skill_loader.py -vv`
**Gate**: Quick
**Commit**: `feat: add versioned resume optimizer skill`
- _Requirements: FR-009, FR-014, P4-AC1, G-20, G-21_
- _Design: Resume Generator_

### T18: Implementar Resume Generator com saída estruturada e evidências
**Depends on**: T17
**Where**: `src/services/resume_generator.py`
**Files**: `src/services/resume_generator.py`, `tests/unit/test_resume_generator.py`
**Do**: Montar prompt com dados não confiáveis delimitados; chamar LLM adapter; validar saída no schema `ResumeDraft`; incluir palavras-chave, evidências e lacunas; nunca alterar profile.
**Tests**: unit com LLM mock para saída válida, saída sem evidência (marcar lacuna), tentativa de campo inventado removida/bloqueada, profile inalterado.
**Done when**: draft válido é gerado com refs de evidência e sem mutação do Master Resume.
**Verify**: `.venv/bin/python -m pytest tests/unit/test_resume_generator.py -vv`
**Gate**: Quick
**Commit**: `feat: generate evidence-backed resume drafts`
- _Requirements: FR-009, P4-AC1..P4-AC9_
- _Design: Resume Generator_

### Phase 5: Validation, Export & Workflow

### T19: Implementar Resume Validator determinístico
**Depends on**: T18
**Where**: `src/services/resume_validator.py`
**Files**: `src/services/resume_validator.py`, `tests/unit/test_resume_validator.py`
**Do**: Validar nomes/datas/cargos/skills contra perfil e evidências; bloquear afirmação sem evidência; separar lacunas; impedir aprovação quando inválido.
**Tests**: unit para conflito factual, skill inventada, lacuna em seção correta, draft válido.
**Done when**: drafts inválidos são bloqueados com motivos rastreáveis.
**Verify**: `.venv/bin/python -m pytest tests/unit/test_resume_validator.py -vv`
**Gate**: Quick
**Commit**: `feat: validate resume drafts against evidence`
- _Requirements: FR-009, FR-010, P4-AC6..P4-AC12_
- _Design: Resume Validator_

### T20: Implementar exportadores PDF/MD/DOCX da mesma versão
**Depends on**: T19
**Where**: `src/services/exporters/service.py`
**Files**: `src/services/exporters/md_exporter.py`, `src/services/exporters/pdf_exporter.py`, `src/services/exporters/docx_exporter.py`, `src/services/exporters/service.py`, `tests/unit/test_exporters.py`
**Do**: Renderizar de um conteúdo canônico único; salvar no workspace; calcular hash; registrar metadados por formato.
**Tests**: unit para equivalência semântica MD/DOCX/PDF-text, mesmo draft_id/versão, bloqueio de path fora do workspace.
**Done when**: três arquivos são gerados para o mesmo draft aprovado com metadados consistentes.
**Verify**: `.venv/bin/python -m pytest tests/unit/test_exporters.py -vv`
**Gate**: Quick
**Commit**: `feat: export approved drafts to pdf md docx`
- _Requirements: FR-010, P5-AC1, P5-AC2, RNF-006_
- _Design: Document Exporters_

### T21: Implementar workflow LangGraph com checkpoints e idempotência
**Depends on**: T20
**Where**: `src/workflow/graph.py`
**Files**: `src/workflow/graph.py`, `src/workflow/state.py`, `tests/integration/test_workflow_resume.py`
**Do**: Grafo com nós de busca/análise/match/rag/geração/validação/export; checkpoints por run; IDs determinísticos para jobs/drafts/exports.
**Tests**: integration para interrupção simulada + retomada sem duplicar registros.
**Done when**: reexecução retoma etapa segura e não duplica dados/arquivos.
**Verify**: `.venv/bin/python -m pytest tests/integration/test_workflow_resume.py -vv`
**Gate**: Full
**Commit**: `feat: add resumable workflow checkpoints`
- _Requirements: FR-012, P5-AC4, G-13_
- _Design: LangGraph Workflow_

### T22: Implementar registro de skill execution e trilha de aprovação/exportação
**Depends on**: T21
**Where**: `src/services/audit.py`
**Files**: `src/infra/repositories/skill_execution_repo.py`, `src/services/audit.py`, `tests/integration/test_skill_audit.py`
**Do**: Registrar versão/hash da skill, schema, estado, referências não sensíveis; registrar aprovação/exportação com ator local e versão.
**Tests**: integration para presença de metadados de skill e auditoria de aprovação/exportação sem PII.
**Done when**: cada geração/exportação possui trilha local rastreável.
**Verify**: `.venv/bin/python -m pytest tests/integration/test_skill_audit.py -vv`
**Gate**: Full
**Commit**: `feat: audit skill and export executions`
- _Requirements: FR-014, P4-AC1, P5-AC6, P5-AC7_
- _Design: Persistence Layer_

### Phase 6: API/UI & Audit

### T23: Implementar API local FastAPI para fluxo MVP
**Depends on**: T22
**Where**: `src/api/main.py`
**Files**: `src/api/main.py`, `src/api/routes_profiles.py`, `src/api/routes_jobs.py`, `src/api/routes_drafts.py`, `src/api/routes_applications.py`, `tests/integration/test_api_flow.py`
**Do**: Endpoints locais para importar/revisar/confirmar perfil, buscar vagas, avaliar, gerar, aprovar, exportar, salvar status, excluir dados. Regras no backend.
**Tests**: integration para fluxo feliz, bloqueio de exportação sem aprovação, status manual válido/inválido, exclusão.
**Done when**: API executa fluxo MVP local ponta a ponta.
**Verify**: `.venv/bin/python -m pytest tests/integration/test_api_flow.py -vv`
**Gate**: Full
**Commit**: `feat: add local api for mvp flow`
- _Requirements: FR-001..FR-013, P1-P5_
- _Design: Local API + Minimal UI_

### T24: Implementar UI web mínima local
**Depends on**: T23
**Where**: `ui/index.html`
**Files**: `ui/index.html`, `ui/app.js`, `ui/styles.css`, `tests/integration/test_ui_smoke.py`
**Do**: Telas mínimas para perfil/upload, busca/lista de vagas, análise/lacunas, revisão/aprovação e exportação; UI chama API local e só renderiza.
**Tests**: smoke de API servindo UI e contrato dos endpoints usados; walk manual para estados principais.
**Done when**: usuário consegue operar fluxo MVP pela UI local.
**Verify**: `.venv/bin/python -m pytest tests/integration/test_ui_smoke.py -vv`
**Gate**: Full
**Commit**: `feat: add minimal local web ui`
- _Requirements: A-003, NFR-007, P1-P5_
- _Design: Local API + Minimal UI_

### T25: Cobrir guardrails de segurança e idempotência com testes de integração
**Depends on**: T24
**Where**: `tests/integration/test_security_guardrails.py`
**Files**: `tests/integration/test_security_guardrails.py`, `tests/integration/test_idempotency.py`
**Do**: Testes para isolamento de workspace, sem PII em payload de busca, prompt injection ignorado, path traversal bloqueado, reexecução sem duplicatas.
**Tests**: integration dedicados aos cenários G-01/G-02/G-05/G-06/G-10/G-13.
**Done when**: cenários de segurança/idempotência críticos passam.
**Verify**: `.venv/bin/python -m pytest tests/integration/test_security_guardrails.py tests/integration/test_idempotency.py -vv`
**Gate**: Full
**Commit**: `test: cover security and idempotency guardrails`
- _Requirements: G-01, G-02, G-05, G-06, G-10, G-13, SC-006_
- _Design: Risks & Concerns_

## Checks

**C1** - Importação aceita apenas PDF/DOCX válido dentro do limite e rejeita inválidos sem salvar parcial (RF-02, P1 AC2).
Proof: `.venv/bin/python -m pytest tests/unit/test_profile_import.py -vv`

**C2** - Extração mantém campos ausentes sem inventar dados (RF-03, P1 AC3/AC4).
Proof: `.venv/bin/python -m pytest tests/unit/test_profile_extractor.py -vv`

**C3** - Master Resume é versionado e não é sobrescrito por geração/exportação (RF-05, P1 AC6/AC7).
Proof: `.venv/bin/python -m pytest tests/integration/test_profile_repo.py -vv`

**C4** - Exclusão local remove dados/arquivos do workspace (RF-24, P1 AC10).
Proof: `.venv/bin/python -m pytest tests/integration/test_data_deletion.py -vv`

**C5** - Busca usa apenas parâmetros profissionais e não envia PII/currículo (G-01, P2 AC1/AC2).
Proof: `.venv/bin/python -m pytest tests/unit/test_job_adapters.py -vv`

**C6** - Fontes falhas retornam erro controlado com resultado parcial (RNF-03, P2 AC7).
Proof: `.venv/bin/python -m pytest tests/integration/test_api_flow.py -k partial_source_failure -vv`

**C7** - Normalização preserva proveniência e dedupe consolida repetidas (RF-09/RF-10, P2 AC3/AC4).
Proof: `.venv/bin/python -m pytest tests/unit/test_job_normalizer_deduper.py -vv`

**C8** - Vaga sem evidência atual não é marcada ativa (RF-11, P2 AC5).
Proof: `.venv/bin/python -m pytest tests/unit/test_job_analyzer.py -k unverified -vv`

**C9** - Matching mostra correspondências/lacunas rastreáveis e não probabilidade de contratação (RF-13, P3 AC1/AC3/AC5).
Proof: `.venv/bin/python -m pytest tests/unit/test_matching.py -vv`

**C10** - RAG recupera apenas evidências do workspace alvo (RF-14/G-02, P3 AC4).
Proof: `.venv/bin/python -m pytest tests/integration/test_rag.py -vv`

**C11** - Geração carrega skill versionada e registra hash/versão no draft (RF-25/RF-31, P4 AC1).
Proof: `.venv/bin/python -m pytest tests/unit/test_skill_loader.py -vv`

**C12** - Draft sem evidência não vira afirmação válida; lacuna fica separada (RF-16/RF-17/G-08, P4 AC6/AC7).
Proof: `.venv/bin/python -m pytest tests/unit/test_resume_generator.py -vv`

**C13** - Validator bloqueia conflito factual/invenção antes de exportar (RF-18, P4 AC10).
Proof: `.venv/bin/python -m pytest tests/unit/test_resume_validator.py -vv`

**C14** - Aprovação humana explícita é obrigatória para exportação (RF-19/G-09, P4 AC11).
Proof: `.venv/bin/python -m pytest tests/integration/test_api_flow.py -k approval_required -vv`

**C15** - Exportação gera PDF/MD/DOCX da mesma versão aprovada (RF-20/RNF-07, P5 AC1).
Proof: `.venv/bin/python -m pytest tests/unit/test_exporters.py -vv`

**C16** - Reexecução/retomada não duplica vagas, drafts ou exports (RF-22/G-13, P5 AC4).
Proof: `.venv/bin/python -m pytest tests/integration/test_idempotency.py -vv`

**C17** - Auditoria registra ações sem PII/segredos (G-11/G-15, P5 AC6/AC7).
Proof: `.venv/bin/python -m pytest tests/integration/test_skill_audit.py -vv`

**C18** - Conteúdo de vaga com prompt injection não dispara ação não autorizada (G-05/G-06, P2 AC8).
Proof: `.venv/bin/python -m pytest tests/integration/test_security_guardrails.py -k prompt_injection -vv`

## Handoff
- **Current task**: T24 (próxima)
- **Status**: In Progress
- **Next**: implementar T24 UI web mínima local (`ui/index.html`, `ui/app.js`, `ui/styles.css`, `tests/integration/test_ui_smoke.py`) para operar fluxo MVP pela UI local
- **Files changed**: T10-T23 (todos implementados e testados) + `ui/*`, `tests/integration/test_ui_smoke.py`
- **Decisions made**: execução inline; sem commits; build `.venv/bin/python`; Docker Postgres ativo; export só md/pdf/docx aprovado; validação de path de workspace em export; LangGraph workflow com checkpoint idempotente; auditoria de skill execution e export approval; FastAPI API local; UI web mínima chama API local e apenas renderiza
- **Blockers**: nenhum técnico; interface de apoio apenas

## Already Verified
- T1-T16: implementados (gate verde anterior)
- T17: `tests/unit/test_skill_loader.py` PASS
- T18: `tests/unit/test_resume_generator.py` PASS
- T19: `tests/unit/test_resume_validator.py` PASS
- T20: `tests/unit/test_exporters.py` + `tests/unit/test_document_export.py` PASS
- T21: `tests/integration/test_workflow_resume.py` PASS
- T22: `tests/integration/test_skill_audit.py` PASS
- T23: `tests/integration/test_api_flow.py` PASS (4/4)
- Gate atual: `.venv/bin/python -m ruff check . && .venv/bin/python -m mypy src && DATABASE_URL=postgresql+psycopg://career:career@localhost:5432/career_agent .venv/bin/python -m pytest -q` PASS (53 passed)
