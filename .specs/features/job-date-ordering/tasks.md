# job-date-ordering Tasks

## Execution Protocol

Executar com `tlc-spec-driven`. Cada tarefa inclui testes e um commit local. Não executar migrações em banco da aplicação.

**Design**: `.specs/features/job-date-ordering/design.md`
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
T2 -> T4
T3 -> T5
T4 -> T5
T5 -> T6
```

## Task Breakdown

### T1: Normalizar datas das fontes

**What**: Normalizar datas das fontes conforme o design aprovado.
**Where**: `services/job_service/dates.py`
**Depends on**: None
**Requirement**: DATE-02, DATE-03, DATE-04

**Done when**:
- [x] Datas relativas usam instante de coleta e precisão.
- [x] Testes de test_normalized_dates passam no gate correspondente.

**Tests**: unit
**Gate**: quick
**Commit**: feat(job-date-ordering): normalizar datas das fontes

### T2: Filtrar período de publicação

**What**: Filtrar período de publicação conforme o design aprovado.
**Where**: `services/job_service/date_filter.py`
**Depends on**: T1
**Requirement**: DATE-01, DATE-02, DATE-03, DATE-05, DATE-06, DATE-07

**Done when**:
- [x] Corte de sete dias e ausência de data cobertos.
- [x] Testes de test_publication_cutoff passam no gate correspondente.

**Tests**: unit
**Gate**: quick
**Commit**: feat(job-date-ordering): filtrar período de publicação

### T3: Aplicar filtro na busca

**What**: Aplicar filtro na busca conforme o design aprovado.
**Where**: `services/job_service/search.py`
**Depends on**: T2
**Requirement**: DATE-04, DATE-05, DATE-06

**Done when**:
- [x] Paginação e descartes respeitam capacidades das fontes.
- [x] Testes de test_search_date_filter passam no gate correspondente.

**Tests**: integration
**Gate**: full
**Commit**: feat(job-date-ordering): aplicar filtro na busca

### T4: Ordenar busca armazenada

**What**: Ordenar busca armazenada conforme o design aprovado.
**Where**: `services/job_service/order.py`
**Depends on**: T2
**Requirement**: DATE-08, DATE-09, DATE-10, DATE-11, DATE-12, DATE-13

**Done when**:
- [x] Relevância e desempate, publicação e coleta testados.
- [x] Testes de test_stored_search_order passam no gate correspondente.

**Tests**: unit
**Gate**: quick
**Commit**: feat(job-date-ordering): ordenar busca armazenada

### T5: Expor resultados por busca

**What**: Expor resultados por busca conforme o design aprovado.
**Where**: `services/job_service/search_api.py`
**Depends on**: T3, T4
**Requirement**: DATE-08, DATE-13

**Done when**:
- [x] Ordenação reutiliza busca sem chamadas externas.
- [x] Testes de test_search_session_order passam no gate correspondente.

**Tests**: integration
**Gate**: full
**Commit**: feat(job-date-ordering): expor resultados por busca

### T6: Adicionar filtros à interface

**What**: Adicionar filtros à interface conforme o design aprovado.
**Where**: `ui/app.js`
**Depends on**: T5
**Requirement**: DATE-01, DATE-03, DATE-08, DATE-12, DATE-13

**Done when**:
- [x] Período, ordenação da busca atual e descartes visíveis. Histórico avulso separado.
- [x] Testes de test_date_order_ui passam no gate correspondente.

**Tests**: integration
**Gate**: full
**Commit**: feat(job-date-ordering): adicionar filtros à interface

## Checks

Os seletores abaixo são nomes planejados de testes a criar junto de cada tarefa.

**C1** - WHEN o usuário abre a busca THEN the system SHALL oferecer qualquer data, 24 horas, 3, 7, 14 e 30 dias com qualquer data como padrão. (DATE-01, AC 1)
Proof: `python3 .specs/run_test_gate.py test tests/integration/test_manual_job_description.py::test_date_order_ui`

**C2** - WHERE SerpAPI ou Jooble não oferecem filtro confirmado, the system SHALL filtrar pela data normalizada após a consulta. (DATE-02, AC 2)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_job_date_ordering.py::test_publication_cutoff`

**C3** - WHERE Tavily oferece filtro de período, the system SHALL aplicá-lo na consulta e conferir a data normalizada localmente. (DATE-03, AC 3)
Proof: `python3 .specs/run_test_gate.py test tests/job_service/test_search_session.py::test_tavily_source_passes_period_and_normalizes_date`

**C4** - WHEN o período é 7 dias THEN the system SHALL ocultar vagas com publicação conhecida anterior ao corte de 7 dias. (DATE-04, AC 4)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_job_date_ordering.py::test_search_date_filter`

**C5** - IF a data não foi informada THEN the system SHALL manter a vaga visível com o rótulo data não informada, salvo quando o usuário optar por ocultá-la. (DATE-05, AC 5)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_job_date_ordering.py::test_search_date_filter`

**C6** - WHEN a fonte retorna uma data relativa THEN the system SHALL usar a data normalizada para o filtro. (DATE-06, AC 6)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_job_date_ordering.py::test_normalized_dates tests/unit/test_job_date_ordering.py::test_search_date_filter`

**C7** - WHEN o corte descarta resultados THEN the system SHALL informar a quantidade descartada e buscar páginas adicionais se a fonte permitir. (DATE-07, AC 7)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_job_date_ordering.py::test_publication_cutoff`

**C8** - WHEN o usuário troca a ordenação THEN the system SHALL reordenar os resultados atuais sem refazer a busca. (DATE-08, AC 8)
Proof: `python3 .specs/run_test_gate.py test tests/integration/test_manual_job_description.py::test_date_order_ui`

**C9** - WHEN existe perfil confirmado THEN the system SHALL ordenar por cobertura de evidências por padrão, usando a data como desempate. (DATE-09, AC 9)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_job_date_ordering.py::test_stored_search_order`

**C10** - WHEN o usuário escolhe publicação recente THEN the system SHALL colocar datas desconhecidas no fim. (DATE-10, AC 10)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_job_date_ordering.py::test_stored_search_order`

**C11** - WHEN o usuário escolhe encontradas por último THEN the system SHALL ordenar por collected_at decrescente. (DATE-11, AC 11)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_job_date_ordering.py::test_stored_search_order`

**C12** - WHEN o usuário vê um cartão por relevância THEN the system SHALL mostrar o motivo da posição. (DATE-12, AC 12)
Proof: `python3 .specs/run_test_gate.py test tests/integration/test_manual_job_description.py::test_date_order_ui`

**C13** - The system SHALL mostrar apenas a busca atual na lista principal e oferecer o histórico separadamente. (DATE-13, AC 13)
Proof: `python3 .specs/run_test_gate.py test tests/integration/test_manual_job_description.py::test_date_order_ui`

## Handoff

**Settled mid-build:** user: "Reduza isso para apenas 5 links, seja mais economico o possivel". Amostra reduzida para cinco links. Testes direcionados por tarefa, suíte completa no encerramento.
**Dispatched:** none
**Walked:** pending execution
