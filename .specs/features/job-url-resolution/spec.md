# Resolução segura de links — Specification

**Approved**: 2026-12-26 - user: "specs aprovadas"

## Problem Statement

O usuário pode fornecer um link para reaproveitar uma vaga indexada. Links sem correspondência retornam um motivo e oferecem a entrada manual.

## Goals

- [ ] Reaproveitar vagas indexadas e oferecer entrada de texto quando a leitura falhar.
- [ ] Explicar a ausência de vaga indexada sem ler sites externos.

## Out of Scope

| Feature | Reason |
| --- | --- |
| Coleta em sites bloqueados | Gupy, Indeed, LinkedIn e Glassdoor pedem texto até haver permissão clara. |
| Leitura externa, adaptadores e JobPosting | Usuário cancelou a etapa de amostragem com "Nao precisa, esquece essa etapa". |

## Assumptions & Open Questions

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- |
| Histórico | Guardar vagas avulsas fora da lista de busca | user: "Guardar fora da lista de busca (recomendado)" | y |
| Gupy e Indeed | Pedir texto até haver permissão clara | user: "Pedir texto até haver permissão clara (recomendado)" | y |
| Amostra de links | Cancelada | user: "Nao precisa, esquece essa etapa" | y |
| Referência de matching | Usar vagas ordenadas pelo usuário | user: "Vou fornecer vagas ordenadas para referência" | y |

**Open questions:** none.

## User Stories

### P1: Resolver link indexado

**User Story**: Como candidato, quero consultar um link e revisar os dados antes de usar a vaga.

**Why P1**: Necessário para o fluxo descrito no documento de origem.

**Acceptance Criteria**

1. WHEN o usuário informa um link indexado em POST /jobs/resolve-url THEN the system SHALL retornar a prévia da vaga salva sem criar outra vaga.
2. IF o domínio está bloqueado THEN the system SHALL pedir o texto com o motivo na mesma tela.
3. IF a leitura não retorna dados THEN the system SHALL oferecer o campo de descrição com o motivo.
4. WHEN uma prévia é retornada THEN the system SHALL permitir corrigir cargo, empresa e descrição antes de salvar.


---

**Independent Test**: Resolver URL indexada sem salvar e oferecer descrição manual com motivo para URL ausente ou bloqueada.

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| --- | --- | --- | --- |
| URL-01 | P1 | Specify | Pending |
| URL-02 | P1 | Specify | Pending |
| URL-03 | P1 | Specify | Pending |
| URL-04 | P1 | Specify | Pending |

Coverage: 4 total, 0 mapped to tasks, 4 pending.

## Sources

- `docs/Jobrenix special-package.md` — escopo e critérios de aceite.

## Success Criteria

- [ ] Reaproveitar vagas indexadas e oferecer entrada de texto quando a leitura falhar.
- [ ] Explicar a ausência de vaga indexada sem ler sites externos.

## Differences from the source

A leitura externa e a classificação da amostra foram retiradas por decisão do usuário: "Nao precisa, esquece essa etapa" (AD-011).
