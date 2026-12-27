# Cruzamento por evidências Design

**Spec**: `.specs/features/evidence-matching/spec.md`
**Status**: Approved
**Approved**: 2026-12-26 - user: "aprovado"

## Architecture Overview

Segue [design do serviço independente](../../SPECIAL-PACKAGE-DESIGN.md). A API pública delega ao serviço de vagas por HTTP.

## Components

O serviço recebe requisitos e evidências minimizadas em POST /v1/jobs/match. A normalização extrai competências de frases, compara palavras inteiras e aplica sinônimos explícitos. Embeddings locais auxiliam equivalência sem comprovar competências sozinhos. Pesos vêm de config/matching.yaml. A resposta identifica cobertura, lacunas e justificativas. Sem análise disponível, usar extração por títulos ou sinalizar indisponibilidade. A avaliação em lote não chama IA por vaga.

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

Usar casos Java e JavaScript, frases e sinônimos; comparar com vagas ordenadas pelo usuário quando fornecidas.
