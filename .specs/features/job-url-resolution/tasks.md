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
T3 -> T4
T4 -> T5
T5 -> T6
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

### T2: Validar destino de rede

**What**: Validar destino de rede conforme o design aprovado.
**Where**: `services/job_service/url_policy.py`
**Depends on**: T1
**Requirement**: URL-06, URL-07

**Done when**:
- [ ] HTTPS e destinos públicos validados em cada conexão e salto.
- [ ] Testes de test_url_network_policy passam no gate correspondente.

**Tests**: unit
**Gate**: quick
**Commit**: feat(job-url-resolution): validar destino de rede

### T3: Aplicar limites de leitura

**What**: Aplicar limites de leitura conforme o design aprovado.
**Where**: `services/job_service/url_reader.py`
**Depends on**: T2
**Requirement**: URL-08, URL-09, URL-10, URL-11

**Done when**:
- [ ] Limites, bloqueios e dados não confiáveis cobertos.
- [ ] Testes de test_bounded_url_reader passam no gate correspondente.

**Tests**: unit
**Gate**: quick
**Commit**: feat(job-url-resolution): aplicar limites de leitura

### T4: Extrair JobPosting permitido

**What**: Extrair JobPosting permitido conforme o design aprovado.
**Where**: `services/job_service/jobposting.py`
**Depends on**: T3
**Requirement**: URL-03, URL-06

**Done when**:
- [ ] Prévia de página permitida e ausência de dados testadas.
- [ ] Testes de test_jobposting_preview passam no gate correspondente.

**Tests**: unit
**Gate**: quick
**Commit**: feat(job-url-resolution): extrair jobposting permitido

### T5: Expor resolução sem salvar

**What**: Expor resolução sem salvar conforme o design aprovado.
**Where**: `services/job_service/resolve_api.py`
**Depends on**: T4
**Requirement**: URL-02, URL-03, URL-04, URL-05

**Done when**:
- [ ] Motivos e classificação da amostra retornados sem persistência.
- [ ] Testes de test_resolve_url_contract passam no gate correspondente.

**Tests**: integration
**Gate**: full
**Commit**: feat(job-url-resolution): expor resolução sem salvar

### T6: Integrar prévia à tela

**What**: Integrar prévia à tela conforme o design aprovado.
**Where**: `ui/app.js`
**Depends on**: T5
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

**C5** - The system SHALL classificar cada um dos cinco links fornecidos como lido, bloqueado ou sem dados. (URL-05, AC 5)
Proof: `python3 .specs/run_test_gate.py test tests/integration/test_job_url_resolution.py::test_resolve_url_contract`

**C6** - WHEN a leitura pública é autorizada e habilitada após a avaliação da amostra THEN the system SHALL tentar a API pública da plataforma antes de JobPosting. (URL-06, AC 1)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_job_url_resolution.py::test_jobposting_preview`

**C7** - IF a URL ou um redirecionamento aponta para endereço local ou de rede interna THEN the system SHALL recusar a leitura. (URL-07, AC 2)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_job_url_resolution.py::test_url_network_policy`

**C8** - IF a URL não usa https THEN the system SHALL recusar a leitura. (URL-08, AC 3)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_job_url_resolution.py::test_bounded_url_reader`

**C9** - The system SHALL limitar tempo, tamanho, tipo de conteúdo e número de redirecionamentos da resposta. (URL-09, AC 4)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_job_url_resolution.py::test_bounded_url_reader`

**C10** - The system SHALL tratar o texto externo como dado não confiável e limitar seu tamanho antes de enviá-lo à IA. (URL-10, AC 5)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_job_url_resolution.py::test_bounded_url_reader`

**C11** - The system SHALL impedir o envio de currículo ou dados pessoais ao site da vaga. (URL-11, AC 6)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_job_url_resolution.py::test_bounded_url_reader`

## Handoff

**Settled mid-build:** user: "Reduza isso para apenas 5 links, seja mais economico o possivel". Amostra reduzida para cinco links. Testes direcionados por tarefa, suíte completa no encerramento.
**Dispatched:** none
**Walked:** pending execution
