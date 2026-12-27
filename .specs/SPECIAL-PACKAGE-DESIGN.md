# Jobrenix Special Package Design

**Status**: Approved
**Approved**: 2026-12-26 - user: "aprovado"

## Architecture Overview

O serviço independente de vagas executará em processo próprio, com API HTTP interna versionada e armazenamento próprio. O Jobrenix mantém a interface pública local, os perfis, os rascunhos e as exportações. As rotas existentes delegam operações de vagas por um cliente HTTP. O navegador continua falando apenas com a API local do Jobrenix.

```mermaid
flowchart LR
  UI[Interface local] --> API[API Jobrenix]
  API --> Profiles[Perfis e rascunhos]
  API --> Client[Cliente de vagas]
  Client --> Jobs[Serviço de vagas]
  Jobs --> Store[Banco de vagas]
  Jobs --> Sources[Fontes e páginas permitidas]
```

## Code Reuse Analysis

| Componente | Local | Uso |
| --- | --- | --- |
| Busca e adaptadores | `src/services/job_search.py`, `src/infra/sources/` | Migrar regras e adaptadores para o serviço, preservando comportamento por testes de contrato |
| Persistência de vagas | `src/infra/repositories/job_repo.py` | Adaptar a implementação para o banco de vagas |
| Matching | `src/services/matching.py` | Extrair regras para o serviço e corrigir comparação |
| Datas | `src/services/job_origin.py` | Reaproveitar normalização com precisão de data |
| Rascunhos | `src/services/draft_flow.py` | Consumir a vaga e a avaliação pelo cliente HTTP |
| Segurança local | `src/api/main.py` | Manter proteção da interface e dos uploads |

## Integration Points

| Sistema | Contrato |
| --- | --- |
| API Jobrenix | Preserva rotas públicas e IDs de vagas existentes |
| Serviço de vagas | Contratos JSON versionados para busca, consulta, histórico, descrição manual, resolução e matching |
| Banco de vagas | Banco dedicado com migração idempotente dos registros existentes, preservando IDs e workspace |
| Perfil | Envia ao matching apenas competências e evidências necessárias, sem contato ou currículo completo |
| Docker Compose | Serviço com porta interna ou publicada somente em loopback para execução local |

## Components

### Serviço de vagas

- **Location**: novo pacote independente em `services/job_service/`.
- **Interfaces**: API interna `/v1` com modelos próprios versionados.
- **Dependencies**: banco de vagas, configuração de fontes, embeddings locais quando disponíveis.
- **Reuses**: regras de busca, normalização e deduplicação existentes. O pacote não importa módulos internos do Jobrenix após a migração.

### Cliente Jobrenix

- **Location**: novo módulo em `src/infra/`.
- **Interfaces**: buscar, consultar por ID e workspace, criar manual, resolver URL, avaliar cobertura e listar histórico.
- **Dependencies**: HTTP com timeout e credencial interna configurada.
- **Reuses**: modelos públicos adaptados na fronteira e tratamento de erros FastAPI.

### Interface

- **Location**: `ui/app.js` e `ui/index.html`.
- **Interfaces**: escolha de vaga da busca ou descrição/link, revisão da prévia, filtros e ordenação.
- **Dependencies**: rotas públicas do Jobrenix.
- **Reuses**: navegação e revisão existentes.

## Data Models

O serviço persiste vagas com ID estável, workspace, origem, URL opcional, título, empresa, descrição, datas e precisão, requisitos e proveniência. Vagas manuais são excluídas dos resultados da busca e permanecem no histórico.

O contrato de matching recebe requisitos e evidências minimizadas e retorna cobertura, itens atendidos, lacunas, justificativas e indicação de descrição parcial. A avaliação não representa probabilidade de contratação.

A migração preserva os IDs referenciados por rascunhos e aplicações. A cópia deve ser verificável e repetível. A troca de leitura e escrita ocorre após conferir contagens e IDs, sem escrita dupla permanente.

## Error Handling Strategy

| Cenário | Tratamento | Efeito |
| --- | --- | --- |
| Serviço indisponível | Timeout e resposta 503 na API pública | Interface informa indisponibilidade e permite tentar novamente |
| Link bloqueado ou sem dados | Retornar motivo sem salvar | Interface oferece descrição manual |
| Falha em uma fonte | Preservar resultados das demais e status da fonte | Busca parcial identificada |
| Dados inválidos | Validar contrato e retornar 422 | Campos identificados para correção |

## Risks & Concerns

| Concern | Location | Impact | Mitigation |
| --- | --- | --- | --- |
| Leitura de URL arbitrária | resolução de links | Acesso à rede interna | Validar HTTPS, DNS e cada redirecionamento, impedir conexão a IP privado, limitar bytes e tempo |
| Exposição do serviço ao navegador | API interna | Contorno da proteção local | Bind local ou rede interna, credencial interna e ausência de CORS aberto |
| IDs históricos | repositório de vagas | Rascunhos órfãos | Migrar preservando IDs e testar leitura de rascunhos antigos |
| Dados pessoais | matching | Vazamento a fontes externas | Enviar apenas evidências necessárias ao serviço e nunca ao site da vaga |
| Latência por vaga | matching | Busca lenta | Avaliação local em lote sem chamada de IA por vaga |
| Banco de aplicação | migração | Perda de dados | Testar exclusivamente em banco isolado; migração real exige autorização própria |

## Tech Decisions

| Decision | Choice | Rationale |
| --- | --- | --- |
| Fronteira | Serviço independente | Escolha do usuário para evitar acoplamento |
| Comunicação | HTTP JSON versionado | Contrato explícito entre processos |
| Falha do serviço | 503 sem fallback oculto para banco antigo | Evita divergência de dados |
| Migração | Cópia idempotente e corte controlado | Preserva referências existentes |

## Scope

A proteção P0 permanece na API local. O conteúdo e os moldes do currículo seguem a spec existente. A leitura externa depende da avaliação dos cinco links fornecidos. Este design aguarda aprovação antes da criação das tarefas.
