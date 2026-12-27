# Datas e ordenação Design

**Spec**: `.specs/features/job-date-ordering/spec.md`
**Status**: Approved
**Approved**: 2026-12-26 - user: "aprovado"

## Architecture Overview

Segue [design do serviço independente](../../SPECIAL-PACKAGE-DESIGN.md). A API pública delega ao serviço de vagas por HTTP.

## Components

A busca do serviço recebe período opcional e normaliza datas com precisão e instante de coleta. O filtro local confere todas as fontes, inclusive quando a fonte aceita período. A resposta informa descartes e busca páginas adicionais quando disponíveis. A interface mantém o identificador da busca atual e solicita ordenação dos resultados armazenados sem chamar fontes externas. Relevância usa cobertura e data no desempate. Datas ausentes permanecem identificadas e podem ser ocultadas.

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

Fixar o relógio e testar o corte de 7 dias, datas ausentes, ordenação sem novas chamadas e conjunto ordenado pelo usuário.
