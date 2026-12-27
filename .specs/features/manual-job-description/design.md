# Descrição avulsa Design

**Spec**: `.specs/features/manual-job-description/spec.md`
**Status**: Approved
**Approved**: 2026-12-26 - user: "aprovado"

## Architecture Overview

Segue [design do serviço independente](../../SPECIAL-PACKAGE-DESIGN.md). A API pública delega ao serviço de vagas por HTTP.

## Components

O serviço recebe cargo, empresa e descrição em POST /v1/jobs/manual, valida os campos e persiste a origem manual com URL opcional. Retorna o ID estável. A API Jobrenix expõe POST /jobs/manual e POST /jobs/match por meio do cliente. A listagem de busca exclui vagas manuais, que ficam no histórico. O fluxo de rascunho consulta a vaga pelo ID.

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

Importar perfil de teste, cadastrar descrição manual sem URL, cruzar, gerar e aprovar currículo; verificar histórico e ausência na busca.
