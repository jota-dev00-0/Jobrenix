# Descrição avulsa de vaga — Specification

**Approved**: 2026-12-26 - user: "specs aprovadas"

## Problem Statement

Quem tem uma descrição fora da busca precisa cruzá-la com o perfil e gerar um currículo sem inventar um link.

## Goals

- [ ] Gerar cruzamento e currículo a partir de texto, cargo e empresa.
- [ ] Manter vagas avulsas no histórico separado.

## Out of Scope

| Feature | Reason |
| --- | --- |
| Leitura automática de links | Depende da amostra de cinco links. |
| Busca e indexação | O fluxo existente permanece disponível. |

## Assumptions & Open Questions

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- |
| Histórico | Guardar vagas avulsas fora da lista de busca | user: "Guardar fora da lista de busca (recomendado)" | y |
| Gupy e Indeed | Pedir texto até haver permissão clara | user: "Pedir texto até haver permissão clara (recomendado)" | y |
| Amostra de links | Usar cinco links fornecidos pelo usuário | user: "Reduza isso para apenas 5 links, seja mais economico o possivel" | y |
| Referência de matching | Usar vagas ordenadas pelo usuário | user: "Vou fornecer vagas ordenadas para referência" | y |

**Open questions:** none — decisões registradas; amostras de referência ainda serão fornecidas.

## User Stories

### P1: Colar descrição

**User Story**: Como candidato, quero colar uma descrição para comparar meu perfil e gerar um currículo.

**Why P1**: Necessário para o fluxo descrito no documento de origem.

**Acceptance Criteria**

1. WHEN o usuário escolhe colar descrição ou link na tela de Rascunho THEN the system SHALL mostrar a entrada de descrição e os campos de cargo e empresa.
2. WHEN o usuário salva uma descrição com cargo e empresa THEN the system SHALL criar via POST /jobs/manual uma vaga de origem manual com source_url opcional e retornar job_id.
3. IF texto, cargo ou empresa estiverem vazios THEN the system SHALL recusar o salvamento e identificar os campos ausentes.
4. WHEN o usuário solicita POST /jobs/match para uma vaga manual e um perfil confirmado THEN the system SHALL mostrar requisitos atendidos, lacunas e justificativas sem gerar currículo.
5. WHEN o usuário gera currículo para job_id manual THEN the system SHALL permitir a revisão e aprovação pelo fluxo existente.
6. The system SHALL excluir vagas de origem manual da lista de resultados da busca e mantê-las no histórico.

---

**Independent Test**: Importar perfil de teste, cadastrar descrição manual sem URL, cruzar, gerar e aprovar currículo; verificar histórico e ausência na busca.

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| --- | --- | --- | --- |
| JOB-01 | P1 | Specify | Pending |
| JOB-02 | P1 | Specify | Pending |
| JOB-03 | P1 | Specify | Pending |
| JOB-04 | P1 | Specify | Pending |
| JOB-05 | P1 | Specify | Pending |
| JOB-06 | P1 | Specify | Pending |

Coverage: 6 total, 0 mapped to tasks, 6 pending.

## Sources

- `docs/Jobrenix special-package.md` — escopo e critérios de aceite.

## Success Criteria

- [ ] Gerar cruzamento e currículo a partir de texto, cargo e empresa.
- [ ] Manter vagas avulsas no histórico separado.
