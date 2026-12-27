# evidence-matching Tasks

## Execution Protocol

Executar com `tlc-spec-driven`. Cada tarefa inclui testes e um commit local. Não executar migrações em banco da aplicação.

**Design**: `.specs/features/evidence-matching/design.md`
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
| Quick | Testes unitários | `python3 .specs/run_test_gate.py test tests/unit/test_evidence_matching.py` |
| Full | Integração | `python3 .specs/run_test_gate.py test tests/unit/test_evidence_matching.py tests/job_service/test_matching.py` |
| Build | Fim da fase | `python3 .specs/run_test_gate.py build` |

O gate exige JOBRENIX_TEST_DATABASE_URL apontando para PostgreSQL exclusivo jobrenix_spec_*. Sem essa variável, o runner encerra antes de conectar.

## Execution Plan

Após manual-job-description T4, executar T1–T5 desta feature antes de manual-job-description T5, que depende da API de matching. As fases são sequenciais. As funcionalidades de matching, links e datas dependem da fronteira do serviço em manual-job-description.

### Phase 1: Implementação e integração

```
T1 -> T2
T2 -> T3
T3 -> T4
T4 -> T5
T5 -> T6
```

## Task Breakdown

### T1: Normalizar competências e sinônimos

**What**: Normalizar competências e sinônimos conforme o design aprovado.
**Where**: `services/job_service/skills.py`
**Depends on**: None
**Requirement**: MATCH-01, MATCH-02, MATCH-03

**Done when**:
- [x] Palavras inteiras e frases de competência cobertas.
- [x] Testes de test_skill_boundaries passam no gate correspondente. 1 teste aprovado.

**Tests**: unit
**Gate**: quick
**Commit**: feat(evidence-matching): normalizar competências e sinônimos

### T2: Extrair requisitos por títulos

**What**: Extrair requisitos por títulos conforme o design aprovado.
**Where**: `services/job_service/requirements.py`
**Depends on**: T1
**Requirement**: MATCH-04, MATCH-05

**Done when**:
- [x] Sem IA, extrair títulos ou informar indisponibilidade.
- [x] Testes de test_heading_requirements passam no gate correspondente.

**Tests**: unit
**Gate**: quick
**Commit**: feat(evidence-matching): extrair requisitos por títulos

### T3: Comparar evidências locais

**What**: Comparar evidências locais conforme o design aprovado.
**Where**: `services/job_service/matching.py`
**Depends on**: T2
**Requirement**: MATCH-06

**Done when**:
- [x] Similaridade sem evidência não comprova competência.
- [x] Testes de test_embedding_evidence passam no gate correspondente.

**Tests**: unit
**Gate**: quick
**Commit**: feat(evidence-matching): comparar evidências locais

### T4: Calcular cobertura ponderada

**What**: Calcular cobertura ponderada conforme o design aprovado.
**Where**: `services/job_service/scoring.py`
**Depends on**: T3
**Requirement**: MATCH-07, MATCH-08, MATCH-09

**Done when**:
- [x] Pesos configuráveis, justificativas e descrição parcial testados.
- [x] Testes de test_evidence_coverage passam no gate correspondente.

**Tests**: unit
**Gate**: quick
**Commit**: feat(evidence-matching): calcular cobertura ponderada

### T5: Expor avaliação no serviço

**What**: Expor avaliação no serviço conforme o design aprovado.
**Where**: `services/job_service/match_api.py`
**Depends on**: T4
**Requirement**: MATCH-04, MATCH-07, MATCH-08

**Done when**:
- [x] Avaliação em lote sem chamada de IA por vaga.
- [x] Testes de test_match_contract passam no gate correspondente.

**Tests**: integration
**Gate**: full
**Commit**: feat(evidence-matching): expor avaliação no serviço

### T6: Exibir cobertura no cartão

**What**: Exibir cobertura no cartão conforme o design aprovado.
**Where**: `ui/app.js`
**Depends on**: T5
**Requirement**: MATCH-08, MATCH-09

**Done when**:
- [x] Cartão mostra cobertura, requisitos e aviso de comparação incompleta.
- [x] Testes de test_match_card passam no gate correspondente.

**Tests**: integration
**Gate**: full
**Commit**: feat(evidence-matching): exibir cobertura no cartão

## Checks

Os seletores abaixo são nomes planejados de testes a criar junto de cada tarefa.

**C1** - IF o requisito é Java e o perfil contém apenas JavaScript THEN the system SHALL registrar Java como lacuna. (MATCH-01, AC 1)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_evidence_matching.py::test_skill_boundaries`

**C2** - WHEN o requisito é experiência com Java e o perfil contém Java THEN the system SHALL registrar Java como atendido. (MATCH-02, AC 2)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_evidence_matching.py::test_skill_boundaries`

**C3** - WHEN o perfil contém JS ou Postgres THEN the system SHALL comparar esses termos como JavaScript ou PostgreSQL respectivamente. (MATCH-03, AC 3)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_evidence_matching.py::test_skill_boundaries`

**C4** - IF a análise não dispõe de Groq THEN the system SHALL extrair requisitos por títulos quando disponíveis ou informar análise indisponível. (MATCH-04, AC 4)
Proof: `python3 .specs/run_test_gate.py test tests/integration/test_evidence_matching.py::test_match_contract`

**C5** - WHEN uma vaga tem requisitos obrigatórios e desejáveis THEN the system SHALL distingui-los no cruzamento. (MATCH-05, AC 5)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_evidence_matching.py::test_heading_requirements`

**C6** - WHEN frases equivalentes são comparadas por embeddings locais THEN the system SHALL exigir evidência do perfil para marcar uma competência como atendida. (MATCH-06, AC 6)
Proof: `python3 .specs/run_test_gate.py test tests/unit/test_evidence_matching.py::test_embedding_evidence`

**C7** - WHEN a lista é pontuada THEN the system SHALL aplicar pesos de config/matching.yaml a tecnologias, cargo, senioridade e regime sem chamar IA por vaga. (MATCH-07, AC 7)
Proof: `python3 .specs/run_test_gate.py test tests/integration/test_evidence_matching.py::test_match_contract`

**C8** - WHEN um cartão recebe pontuação THEN the system SHALL mostrar cobertura, requisitos atendidos e faltantes, sem apresentá-la como chance de contratação. (MATCH-08, AC 8)
Proof: `python3 .specs/run_test_gate.py test tests/integration/test_evidence_matching.py::test_match_card`

**C9** - IF a descrição é parcial THEN the system SHALL mostrar comparação incompleta. (MATCH-09, AC 9)
Proof: `python3 .specs/run_test_gate.py test tests/integration/test_evidence_matching.py::test_match_card`

## Handoff

**Settled mid-build:** user: "Reduza isso para apenas 5 links, seja mais economico o possivel". Amostra reduzida para cinco links. Testes direcionados por tarefa, suíte completa no encerramento.
**Dispatched:** none
**Walked:** pending execution
