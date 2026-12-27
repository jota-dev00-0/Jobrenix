# Datas e ordenação de vagas — Specification

**Approved**: 2026-12-26 - user: "specs aprovadas"

## Problem Statement

A busca precisa respeitar o período de publicação e permitir ordenar os resultados atuais sem consultar as fontes novamente.

## Goals

- [ ] Filtrar por datas normalizadas e separar resultados atuais do histórico.
- [ ] Ordenar por relevância, publicação ou coleta com motivos visíveis.

## Out of Scope

| Feature | Reason |
| --- | --- |
| Nova busca ao ordenar | O documento exige reordenação local. |
| Vagas manuais na busca | A origem manual fica no histórico separado. |

## Assumptions & Open Questions

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- |
| Histórico | Guardar vagas avulsas fora da lista de busca | user: "Guardar fora da lista de busca (recomendado)" | y |
| Gupy e Indeed | Pedir texto até haver permissão clara | user: "Pedir texto até haver permissão clara (recomendado)" | y |
| Amostra de links | Usar cinco links fornecidos pelo usuário | user: "Reduza isso para apenas 5 links, seja mais economico o possivel" | y |
| Referência de matching | Usar vagas ordenadas pelo usuário | user: "Vou fornecer vagas ordenadas para referência" | y |

**Open questions:** none — decisões registradas; amostras de referência ainda serão fornecidas.

## User Stories

### P1: Filtrar publicação

**User Story**: Como candidato, quero escolher um período antes de buscar vagas.

**Why P1**: Necessário para o fluxo descrito no documento de origem.

**Acceptance Criteria**

1. WHEN o usuário abre a busca THEN the system SHALL oferecer qualquer data, 24 horas, 3, 7, 14 e 30 dias com qualquer data como padrão.
2. WHERE SerpAPI ou Jooble não oferecem filtro confirmado, the system SHALL filtrar pela data normalizada após a consulta.
3. WHERE Tavily oferece filtro de período, the system SHALL aplicá-lo na consulta e conferir a data normalizada localmente.
4. WHEN o período é 7 dias THEN the system SHALL ocultar vagas com publicação conhecida anterior ao corte de 7 dias.
5. IF a data não foi informada THEN the system SHALL manter a vaga visível com o rótulo data não informada, salvo quando o usuário optar por ocultá-la.
6. WHEN a fonte retorna uma data relativa THEN the system SHALL usar a data normalizada para o filtro.
7. WHEN o corte descarta resultados THEN the system SHALL informar a quantidade descartada e buscar páginas adicionais se a fonte permitir.

---

### P1: Ordenar resultados

**User Story**: Como candidato, quero reorganizar a busca atual e entender a relevância.

**Why P1**: Necessário para o fluxo descrito no documento de origem.

**Acceptance Criteria**

8. WHEN o usuário troca a ordenação THEN the system SHALL reordenar os resultados atuais sem refazer a busca.
9. WHEN existe perfil confirmado THEN the system SHALL ordenar por cobertura de evidências por padrão, usando a data como desempate.
10. WHEN o usuário escolhe publicação recente THEN the system SHALL colocar datas desconhecidas no fim.
11. WHEN o usuário escolhe encontradas por último THEN the system SHALL ordenar por collected_at decrescente.
12. WHEN o usuário vê um cartão por relevância THEN the system SHALL mostrar o motivo da posição.
13. The system SHALL mostrar apenas a busca atual na lista principal e oferecer o histórico separadamente.

---

**Independent Test**: Fixar o relógio e testar o corte de 7 dias, datas ausentes, ordenação sem novas chamadas e conjunto ordenado pelo usuário.

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| --- | --- | --- | --- |
| DATE-01 | P1 | Specify | Pending |
| DATE-02 | P1 | Specify | Pending |
| DATE-03 | P1 | Specify | Pending |
| DATE-04 | P1 | Specify | Pending |
| DATE-05 | P1 | Specify | Pending |
| DATE-06 | P1 | Specify | Pending |
| DATE-07 | P1 | Specify | Pending |
| DATE-08 | P1 | Specify | Pending |
| DATE-09 | P1 | Specify | Pending |
| DATE-10 | P1 | Specify | Pending |
| DATE-11 | P1 | Specify | Pending |
| DATE-12 | P1 | Specify | Pending |
| DATE-13 | P1 | Specify | Pending |

Coverage: 13 total, 0 mapped to tasks, 13 pending.

## Sources

- `docs/Jobrenix special-package.md` — escopo e critérios de aceite.

## Success Criteria

- [ ] Filtrar por datas normalizadas e separar resultados atuais do histórico.
- [ ] Ordenar por relevância, publicação ou coleta com motivos visíveis.
