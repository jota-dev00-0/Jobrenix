# Segurança da API local — Specification

**Approved**: 2026-12-26 - user: "specs aprovadas"

## Problem Statement

A API local aceitava origens externas e caminhos de arquivos na importação de perfis. Um site aberto no navegador poderia solicitar a leitura de arquivos locais. A interface é servida pela própria API e já utiliza upload.

## Goals

- [ ] Recusar alterações de origem externa, inclusive POST simples sem pré-verificação.
- [ ] Aceitar apenas hosts locais e importar currículos por upload.

## Out of Scope

| Feature | Reason |
| --- | --- |
| Autenticação de usuários remotos | A interface é local, conforme o documento de origem. |
| Leitura de links de vagas | Entrega posterior, dependente desta proteção. |

## Assumptions & Open Questions

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- |
| Clientes locais sem Origin | Continuam aceitos | Clientes de linha de comando podem omitir Origin; o documento exige conferir a origem quando enviada. | y (interpretação técnica) |

**Open questions:** none for this feature.

## User Stories

### P1: Proteger a API local

**User Story**: Como usuário, quero importar meu currículo localmente sem permitir que sites externos leiam arquivos da máquina.

**Why P1**: A proteção precede as demais entregas.

**Acceptance Criteria**:

1. The system SHALL aceitar apenas os hosts localhost e 127.0.0.1.
2. IF um POST contém Origin diferente da origem da interface THEN the system SHALL responder 403 antes de processar o corpo.
3. IF um POST simples contém Origin externo THEN the system SHALL responder 403 mesmo sem pré-verificação.
4. The system SHALL servir a interface sem habilitar CORS para origens externas.
5. IF a importação recebe apenas um caminho de arquivo THEN the system SHALL recusar a requisição sem ler o arquivo.
6. WHEN o usuário envia um PDF ou DOCX válido pela tela de Perfil THEN the system SHALL importar o arquivo enviado.

**Independent Test**: Usar banco de teste isolado para verificar Host externo, POST simples com Origin externo, tentativas de importação por caminho e upload multipart válido.

## Edge Cases

- IF Origin contém null THEN the system SHALL responder 403 em POST.
- IF Origin usa outra porta THEN the system SHALL responder 403 em POST.

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| --- | --- | --- | --- |
| SEC-01 | P1 | Specify | Pending |
| SEC-02 | P1 | Specify | Pending |
| SEC-03 | P1 | Specify | Pending |
| SEC-04 | P1 | Specify | Pending |
| SEC-05 | P1 | Specify | Pending |
| SEC-06 | P1 | Specify | Pending |
| SEC-07 | P1 | Specify | Pending |
| SEC-08 | P1 | Specify | Pending |

Coverage: 8 total, 0 mapped to tasks, 8 pending.

## Sources

- `docs/Jobrenix special-package.md` — medida de segurança obrigatória P0 e quatro critérios de aceite.

## Success Criteria

- [ ] Os quatro critérios P0 passam com banco de teste isolado.
