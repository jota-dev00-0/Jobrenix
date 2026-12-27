# Resolução segura de links — Specification

**Approved**: 2026-12-26 - user: "specs aprovadas"

## Problem Statement

O usuário pode fornecer um link para reaproveitar uma vaga indexada. A leitura externa depende de autorização e de teste com cinco links fornecidos pelo usuário.

## Goals

- [ ] Reaproveitar vagas indexadas e oferecer entrada de texto quando a leitura falhar.
- [ ] Classificar a amostra antes de decidir sobre adaptadores e JobPosting.

## Out of Scope

| Feature | Reason |
| --- | --- |
| Coleta em sites bloqueados | Gupy, Indeed, LinkedIn e Glassdoor pedem texto até haver permissão clara. |
| Login ou coleta em lote | A origem limita leitura a uma página solicitada sem contornar controles. |

## Assumptions & Open Questions

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- |
| Histórico | Guardar vagas avulsas fora da lista de busca | user: "Guardar fora da lista de busca (recomendado)" | y |
| Gupy e Indeed | Pedir texto até haver permissão clara | user: "Pedir texto até haver permissão clara (recomendado)" | y |
| Amostra de links | Usar cinco links fornecidos pelo usuário | user: "Reduza isso para apenas 5 links, seja mais economico o possivel" | y |
| Referência de matching | Usar vagas ordenadas pelo usuário | user: "Vou fornecer vagas ordenadas para referência" | y |

**Open questions:** none — decisões registradas; amostras de referência ainda serão fornecidas.

## User Stories

### P1: Resolver link indexado

**User Story**: Como candidato, quero consultar um link e revisar os dados antes de usar a vaga.

**Why P1**: Necessário para o fluxo descrito no documento de origem.

**Acceptance Criteria**

1. WHEN o usuário informa um link indexado em POST /jobs/resolve-url THEN the system SHALL retornar a prévia da vaga salva sem criar outra vaga.
2. IF o domínio está bloqueado THEN the system SHALL pedir o texto com o motivo na mesma tela.
3. IF a leitura não retorna dados THEN the system SHALL oferecer o campo de descrição com o motivo.
4. WHEN uma prévia é retornada THEN the system SHALL permitir corrigir cargo, empresa e descrição antes de salvar.
5. The system SHALL classificar cada um dos cinco links fornecidos como lido, bloqueado ou sem dados.

---

### P1: Leitura condicionada

**User Story**: Como candidato, quero ler páginas públicas permitidas quando a amostra justificar a integração.

**Why P1**: Necessário para o fluxo descrito no documento de origem.

**Acceptance Criteria**

1. WHEN a leitura pública é autorizada e habilitada após a avaliação da amostra THEN the system SHALL tentar a API pública da plataforma antes de JobPosting.
2. IF a URL ou um redirecionamento aponta para endereço local ou de rede interna THEN the system SHALL recusar a leitura.
3. IF a URL não usa https THEN the system SHALL recusar a leitura.
4. The system SHALL limitar tempo, tamanho, tipo de conteúdo e número de redirecionamentos da resposta.
5. The system SHALL tratar o texto externo como dado não confiável e limitar seu tamanho antes de enviá-lo à IA.
6. The system SHALL impedir o envio de currículo ou dados pessoais ao site da vaga.

---

**Independent Test**: Após a proteção local e com a amostra fornecida, registrar os resultados dos cinco links; testar bloqueios e redirecionamentos com respostas simuladas.

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| --- | --- | --- | --- |
| URL-01 | P1 | Specify | Pending |
| URL-02 | P1 | Specify | Pending |
| URL-03 | P1 | Specify | Pending |
| URL-04 | P1 | Specify | Pending |
| URL-05 | P1 | Specify | Pending |
| URL-06 | P1 | Specify | Pending |
| URL-07 | P1 | Specify | Pending |
| URL-08 | P1 | Specify | Pending |
| URL-09 | P1 | Specify | Pending |
| URL-10 | P1 | Specify | Pending |
| URL-11 | P1 | Specify | Pending |

Coverage: 11 total, 0 mapped to tasks, 11 pending.

## Sources

- `docs/Jobrenix special-package.md` — escopo e critérios de aceite.

## Success Criteria

- [ ] Reaproveitar vagas indexadas e oferecer entrada de texto quando a leitura falhar.
- [ ] Classificar a amostra antes de decidir sobre adaptadores e JobPosting.

## Differences from the source

A amostra do documento original foi reduzida de dez para cinco links por AD-010.
