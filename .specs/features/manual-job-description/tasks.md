# manual-job-description Tasks

## Execution Protocol

Executar com `tlc-spec-driven`. Cada tarefa inclui testes e um commit local. Não executar migrações em banco da aplicação.

**Design**: `.specs/features/manual-job-description/design.md`
**Status**: Approved
**Approved**: 2026-12-26 - user: "Aprovado, inicie a fase de implementação"
**Build**: `python3 .specs/run_test_gate.py build`

## Test Coverage Matrix

> Guidelines encontrados em pyproject.toml e README.md. Amostras em tests/unit e tests/integration. Cobrir cada AC e casos de erro.

| Code Layer | Required Test Type | Coverage Expectation | Location Pattern | Run Command |
| --- | --- | --- | --- | --- |
| Serviços e regras | unit | Ramos e limites de cada AC | tests/unit/test_*.py | `python3 .specs/run_test_gate.py test tests/unit` |
| Rotas e persistência | integration | Sucesso, falhas e isolamento | tests/integration/test_*.py | `python3 .specs/run_test_gate.py test tests/integration tests/job_service` |
| Interface | integration | Fluxos e estados visíveis | tests/integration/test_*.py | `python3 .specs/run_test_gate.py test tests/integration tests/job_service` |

## Gate Check Commands

| Gate Level | When to Use | Command |
| --- | --- | --- |
| Quick | Testes unitários | `python3 .specs/run_test_gate.py test tests/unit` |
| Full | Integração | `python3 .specs/run_test_gate.py test tests/integration tests/job_service` |
| Build | Fim da fase | `python3 .specs/run_test_gate.py build` |

O gate exige JOBRENIX_TEST_DATABASE_URL apontando para PostgreSQL exclusivo jobrenix_spec_*. Sem essa variável, o runner encerra antes de conectar.

## Execution Plan

As fases são sequenciais. As funcionalidades de matching, links e datas dependem da fronteira do serviço em manual-job-description.

### Phase 1: Implementação e integração

```
T1 -> T2
T2 -> T3
T3 -> T4
T4 -> T5
T5 -> T6
T6 -> T7
```

## Task Breakdown

### T1: Criar serviço HTTP independente

**What**: Criar serviço HTTP independente conforme o design aprovado.
**Where**: `services/job_service/app.py`, `services/job_service/__init__.py`, `services/job_service/pyproject.toml`, `pyproject.toml`, `tests/job_service/test_service_boundary.py`
**Depends on**: None
**Requirement**: Fronteira do serviço independente

**Done when**:
- [x] Contrato /v1, autenticação interna e health check testados.
- [x] Testes de test_service_boundary passam no gate correspondente. Gate com 64 testes aprovados, mypy e Ruff aprovados.

**Tests**: integration
**Gate**: full
**Commit**: feat(manual-job-description): criar serviço http independente

### T2: Criar persistência e migração de vagas

**What**: Criar persistência e migração de vagas conforme o design aprovado.
**Where**: `services/job_service/repository.py`, `services/job_service/models.py`, `services/job_service/migrate.py`, `tests/job_service/conftest.py`, `tests/job_service/test_migration.py`, `.specs/run_test_gate.py`
**Depends on**: T1
**Requirement**: Fronteira do serviço independente

**Done when**:
- [x] IDs e workspaces históricos preservados em migração repetida.
- [x] Testes de test_legacy_job_migration passam no gate correspondente. Gate com 66 testes aprovados, mypy e Ruff aprovados.

**Tests**: integration
**Gate**: full
**Commit**: feat(manual-job-description): criar persistência e migração de vagas

### T3: Implementar criação manual

**What**: Implementar criação manual conforme o design aprovado.
**Where**: `services/job_service/manual.py`, `services/job_service/app.py`, `tests/job_service/test_manual.py`
**Depends on**: T2
**Requirement**: JOB-02, JOB-03, JOB-06

**Done when**:
- [x] Validação, persistência e exclusão da busca testadas.
- [x] Testes de test_manual_job_lifecycle passam no gate correspondente. Gate com 68 testes aprovados, mypy e Ruff aprovados.

**Tests**: integration
**Gate**: full
**Commit**: feat(manual-job-description): implementar criação manual

### T4: Implementar cliente HTTP

**What**: Implementar cliente HTTP conforme o design aprovado.
**Where**: `src/infra/job_service_client.py`, `src/core/config.py`, `tests/unit/test_job_service_client.py`
**Depends on**: T3
**Requirement**: Fronteira do serviço independente

**Done when**:
- [x] Timeout e indisponibilidade retornam erro controlado.
- [x] Testes de test_job_service_client passam no gate correspondente. Gate com 122 testes aprovados, mypy e Ruff aprovados.

**Tests**: unit
**Gate**: quick
**Commit**: feat(manual-job-description): implementar cliente http

### T5: Adaptar rotas de vagas

**What**: Adaptar rotas de vagas conforme o design aprovado.
**Where**: `src/api/routes_jobs.py`
**Depends on**: T4
**Requirement**: JOB-02, JOB-04, JOB-06

**Done when**:
- [x] Rotas públicas delegam ao serviço e isolam workspace.
- [x] Testes de test_manual_job_routes passam no gate correspondente.

**Tests**: integration
**Gate**: full
**Commit**: feat(manual-job-description): adaptar rotas de vagas

### T6: Adaptar consulta no fluxo de rascunho

**What**: Adaptar consulta no fluxo de rascunho conforme o design aprovado.
**Where**: `src/services/draft_flow.py`
**Depends on**: T5
**Requirement**: JOB-05

**Done when**:
- [x] Rascunhos novos e históricos consultam IDs pelo cliente.
- [x] Testes de test_remote_job_draft passam no gate correspondente.

**Tests**: integration
**Gate**: full
**Commit**: feat(manual-job-description): adaptar consulta no fluxo de rascunho

### T7: Adicionar entrada manual à tela

**What**: Adicionar entrada manual à tela conforme o design aprovado.
**Where**: `ui/app.js`, `ui/index.html`, `docker-compose.yml`, `README.md`, `tests/integration/test_manual_job_description.py`
**Depends on**: T6
**Requirement**: JOB-01, JOB-04, JOB-05

**Done when**:
- [x] Tela permite preencher, cruzar e gerar com vaga manual.
- [x] Testes de test_manual_job_ui passam no gate correspondente. Teste de integração da tela e aprovação de currículo aprovados.

**Tests**: integration
**Gate**: full
**Commit**: feat(manual-job-description): adicionar entrada manual à tela

## Checks

Os seletores abaixo são nomes planejados de testes a criar junto de cada tarefa.

**C1** - WHEN o usuário escolhe colar descrição ou link na tela de Rascunho THEN the system SHALL mostrar a entrada de descrição e os campos de cargo e empresa. (JOB-01, AC 1)
Proof: `python3 .specs/run_test_gate.py test tests/integration/test_manual_job_description.py::test_manual_job_ui`

**C2** - WHEN o usuário salva uma descrição com cargo e empresa THEN the system SHALL criar via POST /jobs/manual uma vaga de origem manual com source_url opcional e retornar job_id. (JOB-02, AC 2)
Proof: `python3 .specs/run_test_gate.py test tests/integration/test_manual_job_description.py::test_manual_job_routes`

**C3** - IF texto, cargo ou empresa estiverem vazios THEN the system SHALL recusar o salvamento e identificar os campos ausentes. (JOB-03, AC 3)
Proof: `python3 .specs/run_test_gate.py test tests/job_service/test_manual.py::test_manual_job_lifecycle`

**C4** - WHEN o usuário solicita POST /jobs/match para uma vaga manual e um perfil confirmado THEN the system SHALL mostrar requisitos atendidos, lacunas e justificativas sem gerar currículo. (JOB-04, AC 4)
Proof: `python3 .specs/run_test_gate.py test tests/integration/test_manual_job_description.py::test_manual_job_ui`

**C5** - WHEN o usuário gera currículo para job_id manual THEN the system SHALL permitir a revisão e aprovação pelo fluxo existente. (JOB-05, AC 5)
Proof: `python3 .specs/run_test_gate.py test tests/integration/test_manual_job_description.py::test_manual_job_ui`

**C6** - The system SHALL excluir vagas de origem manual da lista de resultados da busca e mantê-las no histórico. (JOB-06, AC 6)
Proof: `python3 .specs/run_test_gate.py test tests/integration/test_manual_job_description.py::test_manual_job_routes`

## Handoff

**Settled mid-build:** user: "Reduza isso para apenas 5 links, seja mais economico o possivel". Amostra reduzida para cinco links. Testes direcionados por tarefa, suíte completa no encerramento.
**Dispatched:** none
**Walked:** pending execution
