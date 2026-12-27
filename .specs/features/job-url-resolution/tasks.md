# job-url-resolution Tasks

## Execution Protocol

Executar com `tlc-spec-driven`. Cada tarefa inclui testes e um commit local. Não executar migrações em banco da aplicação.

**Design**: `.specs/features/job-url-resolution/design.md`
**Status**: Approved
**Approved**: 2026-12-26 - user: "Aprovado, inicie a fase de implementação"
**Build**: `.venv/bin/python -m mypy && .venv/bin/python -m mypy services/job_service && .venv/bin/python -m ruff check src services/job_service tests`

## Test Coverage Matrix

> Guidelines encontrados em pyproject.toml e README.md. Amostras em tests/unit e tests/integration. Cobrir cada AC e casos de erro.

| Code Layer | Required Test Type | Coverage Expectation | Location Pattern | Run Command |
| --- | --- | --- | --- | --- |
| Serviços e regras | unit | Ramos e limites de cada AC | tests/unit/test_*.py | `python3 .specs/run_test_gate.py test tests/unit` |
| Rotas e persistência | integration | Sucesso, falhas e isolamento | tests/integration/test_*.py | `python3 .specs/run_test_gate.py test tests/integration` |
| Interface | integration | Fluxos e estados visíveis | tests/integration/test_*.py | `python3 .specs/run_test_gate.py test tests/integration` |

## Gate Check Commands

| Gate Level | When to Use | Command |
| --- | --- | --- |
| Quick | Testes unitários | `python3 .specs/run_test_gate.py test tests/unit` |
| Full | Integração | `python3 .specs/run_test_gate.py test tests/integration` |
| Build | Fim da fase | `python3 .specs/run_test_gate.py build` |

O gate exige JOBRENIX_TEST_DATABASE_URL apontando para PostgreSQL exclusivo jobrenix_spec_*. Sem essa variável, o runner encerra antes de conectar.

## Execution Plan

As fases são sequenciais. As funcionalidades de matching, links e datas dependem da fronteira do serviço em manual-job-description.

### Phase 1: Implementação e integração

```
T1 -> T2
T2 -> T3
```

## Task Breakdown

### T1: Consultar vaga indexada por URL

**What**: Consultar vaga indexada por URL conforme o design aprovado.
**Where**: `services/job_service/url_lookup.py`
**Depends on**: None
**Requirement**: URL-01, URL-04

**Done when**:
- [x] Prévia de vaga existente sem gravação.
- [x] Testes de test_indexed_url_preview passam no gate correspondente.

**Tests**: integration
**Gate**: full
**Commit**: feat(job-url-resolution): consultar vaga indexada por url

### T2: Expor resolução sem salvar

**What**: Expor resolução sem salvar conforme o design aprovado.
**Where**: `services/job_service/resolve_api.py`
**Depends on**: T1
**Requirement**: URL-01, URL-02, URL-03, URL-04

**Done when**:
- [x] Motivos e prévia indexada retornados sem persistência.
- [x] Testes de test_resolve_url_contract passam no gate correspondente.

**Tests**: integration
**Gate**: full
**Commit**: feat(job-url-resolution): expor resolução sem salvar

### T3: Integrar prévia à tela

**What**: Integrar prévia à tela conforme o design aprovado.
**Where**: `ui/app.js`
**Depends on**: T2
**Requirement**: URL-02, URL-03, URL-04

**Done when**:
- [ ] Bloqueio abre campo manual e prévia editável.
- [ ] Testes de test_url_resolution_ui passam no gate correspondente.

**Tests**: integration
**Gate**: full
**Commit**: feat(job-url-resolution): integrar prévia à tela

## Checks

Os seletores abaixo são nomes planejados de testes a criar junto de cada tarefa.

**C1** - WHEN o usuário informa um link indexado em POST /jobs/resolve-url THEN the system SHALL retornar a prévia da vaga salva sem criar outra vaga. (URL-01, AC 1)
Proof: `python3 .specs/run_test_gate.py test tests/integration/test_job_url_resolution.py::test_indexed_url_preview`

**C2** - IF o domínio está bloqueado THEN the system SHALL pedir o texto com o motivo na mesma tela. (URL-02, AC 2)
Proof: `python3 .specs/run_test_gate.py test tests/integration/test_job_url_resolution.py::test_url_resolution_ui`

**C3** - IF a leitura não retorna dados THEN the system SHALL oferecer o campo de descrição com o motivo. (URL-03, AC 3)
Proof: `python3 .specs/run_test_gate.py test tests/integration/test_job_url_resolution.py::test_url_resolution_ui`

**C4** - WHEN uma prévia é retornada THEN the system SHALL permitir corrigir cargo, empresa e descrição antes de salvar. (URL-04, AC 4)
Proof: `python3 .specs/run_test_gate.py test tests/integration/test_job_url_resolution.py::test_url_resolution_ui`

## Handoff

**Settled mid-build:** user: "Nao precisa, esquece essa etapa". Leitura externa e amostra canceladas. Escopo restante: URL indexada e fallback manual.
**Dispatched:** none
**Walked:** pending execution
