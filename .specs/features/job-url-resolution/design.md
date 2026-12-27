# Resolução de links Design

**Spec**: `.specs/features/job-url-resolution/spec.md`
**Status**: Approved
**Approved**: 2026-12-26 - user: "aprovado"

## Architecture Overview

Segue [design do serviço independente](../../SPECIAL-PACKAGE-DESIGN.md). A API pública delega ao serviço de vagas por HTTP.

## Components

POST /v1/jobs/resolve-url consulta primeiro a vaga indexada no workspace e retorna prévia sem salvar. A leitura externa foi cancelada nesta entrega. Links bloqueados ou sem vaga indexada pedem texto com motivo. Não há conexão de rede ao site da vaga. A prévia editada é salva pelo fluxo manual.

## Code Reuse Analysis

Reutilizar os contratos públicos atuais e migrar as regras relevantes de `src/services/` e `src/infra/` para o serviço, mantendo testes de contrato na integração.

## Error Handling Strategy

Validar entradas no serviço. Propagar falhas com códigos e mensagens definidos no contrato. A API pública informa indisponibilidade quando o serviço não responde.

## Risks & Concerns

| Concern | Mitigation |
| --- | --- |
| Divergência entre processos | Testes de contrato e versão explícita da API |
| Regressão em dados existentes | Testes com banco isolado e IDs históricos |

## Verification

Testar URL indexada e fallback manual sem consultar sites externos.
