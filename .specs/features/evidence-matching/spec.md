# Cruzamento por evidências — Specification

**Approved**: 2026-12-26 - user: "specs aprovadas"

## Problem Statement

O cruzamento atual pode confundir Java com JavaScript e perder competências em frases. A cobertura precisa ser explicável e utilizável sem Groq.

## Goals

- [ ] Comparar competências por palavras inteiras e extrair competências de frases.
- [ ] Exibir cobertura de evidências com justificativas.

## Out of Scope

| Feature | Reason |
| --- | --- |
| Chance de contratação | O indicador mede cobertura de evidências conforme RF-13. |
| IA obrigatória por vaga | A lista deve funcionar sem chamada de IA por vaga. |

## Assumptions & Open Questions

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- |
| Histórico | Guardar vagas avulsas fora da lista de busca | user: "Guardar fora da lista de busca (recomendado)" | y |
| Gupy e Indeed | Pedir texto até haver permissão clara | user: "Pedir texto até haver permissão clara (recomendado)" | y |
| Amostra de links | Usar cinco links fornecidos pelo usuário | user: "Reduza isso para apenas 5 links, seja mais economico o possivel" | y |
| Referência de matching | Usar vagas ordenadas pelo usuário | user: "Vou fornecer vagas ordenadas para referência" | y |

**Open questions:** none — decisões registradas; amostras de referência ainda serão fornecidas.

## User Stories

### P1: Comparar requisitos

**User Story**: Como candidato, quero entender quais requisitos têm evidência no perfil.

**Why P1**: Necessário para o fluxo descrito no documento de origem.

**Acceptance Criteria**

1. IF o requisito é Java e o perfil contém apenas JavaScript THEN the system SHALL registrar Java como lacuna.
2. WHEN o requisito é experiência com Java e o perfil contém Java THEN the system SHALL registrar Java como atendido.
3. WHEN o perfil contém JS ou Postgres THEN the system SHALL comparar esses termos como JavaScript ou PostgreSQL respectivamente.
4. IF a análise não dispõe de Groq THEN the system SHALL extrair requisitos por títulos quando disponíveis ou informar análise indisponível.
5. WHEN uma vaga tem requisitos obrigatórios e desejáveis THEN the system SHALL distingui-los no cruzamento.
6. WHEN frases equivalentes são comparadas por embeddings locais THEN the system SHALL exigir evidência do perfil para marcar uma competência como atendida.
7. WHEN a lista é pontuada THEN the system SHALL aplicar pesos de config/matching.yaml a tecnologias, cargo, senioridade e regime sem chamar IA por vaga.
8. WHEN um cartão recebe pontuação THEN the system SHALL mostrar cobertura, requisitos atendidos e faltantes, sem apresentá-la como chance de contratação.
9. IF a descrição é parcial THEN the system SHALL mostrar comparação incompleta.

---

**Independent Test**: Usar casos Java e JavaScript, frases e sinônimos; comparar com vagas ordenadas pelo usuário quando fornecidas.

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| --- | --- | --- | --- |
| MATCH-01 | P1 | Specify | Pending |
| MATCH-02 | P1 | Specify | Pending |
| MATCH-03 | P1 | Specify | Pending |
| MATCH-04 | P1 | Specify | Pending |
| MATCH-05 | P1 | Specify | Pending |
| MATCH-06 | P1 | Specify | Pending |
| MATCH-07 | P1 | Specify | Pending |
| MATCH-08 | P1 | Specify | Pending |
| MATCH-09 | P1 | Specify | Pending |

Coverage: 9 total, 0 mapped to tasks, 9 pending.

## Sources

- `docs/Jobrenix special-package.md` — escopo e critérios de aceite.

## Success Criteria

- [ ] Comparar competências por palavras inteiras e extrair competências de frases.
- [ ] Exibir cobertura de evidências com justificativas.
