# AI Career Agent MVP

Agente local de IA para busca de vagas e personalização de currículos (ATS-friendly), com execução totalmente local, aprovação humana antes da exportação e proteção de dados.

## O que faz

- Importa e estrutura o currículo do usuário (PDF/DOCX) como **Master Resume** versionado, sem inventar dados.
- Busca vagas em fontes autorizadas (Tavily, Bright Data, Radar de Empregos) com normalização, deduplicação e estado de verificação.
- Avalia compatibilidade vaga × perfil com **matching explicável** (correspondências, lacunas, justificativas), sem score de probabilidade de contratação.
- Gera rascunho de currículo direcionado à vaga usando a skill interna `career_resume_optimizer`, com rastreio de evidências e lacunas separadas.
- Valida o rascunho contra evidências antes de liberar exportação.
- Exporta a versão aprovada em **PDF, Markdown (.md) e DOCX** (mesmo conteúdo/versão).
- Permite salvar oportunidades e acompanhar status manualmente.
- Suporta exclusão local de dados, checkpoints de workflow e trilha de auditoria sanitizada.

## Stack

- Python 3.12 + FastAPI (API local)
- LangGraph (orquestração do workflow com checkpoints)
- Pydantic (schemas/validação)
- PostgreSQL + pgvector (Docker local) para persistência e busca vetorial (Candidate RAG)
- pytest, ruff, mypy (qualidade e testes)

## Estrutura

```
ai-career-agent-generator/
├── pyproject.toml
├── docker-compose.yml            # Postgres + pgvector local
├── .env.example                  # variáveis de ambiente
├── config/matching.yaml          # pesos/limiares de matching
├── docs/requisitos.md            # baseline de requisitos (RF/G/RNF)
├── .specs/features/ai-career-agent-mvp/
│   ├── spec.md                   # spec técnica aprovada
│   ├── design.md                 # design de arquitetura
│   └── tasks.md                  # plano de execução (T1..T25)
├── skills/career_resume_optimizer/SKILL.md   # skill versionada (CC BY-NC-SA 4.0)
├── src/
│   ├── core/                     # config + workspace (bloqueio de traversal)
│   ├── domain/                   # schemas Pydantic + enums
│   ├── infra/                    # db, repositórios, adapters (LLM/embeddings/sources)
│   ├── services/                 # perfil, busca, normalização, matching, RAG, geração, validação, exportação, exclusão, auditoria
│   ├── workflow/                 # LangGraph grafo + estado
│   └── api/                      # FastAPI rotas locais + UI estática
├── ui/                           # UI web mínima local (index.html, app.js, styles.css)
└── tests/
    ├── unit/                     # testes de domínio/serviço
    └── integration/              # testes de DB, API, workflow, segurança, idempotência, UI
```

## Execução local

### 1. Ambiente virtual e dependências

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env   # ajuste credenciais se houver
```

### 2. Banco de dados (PostgreSQL + pgvector)

```bash
docker compose up -d
```

O banco fica em `127.0.0.1:5432`, banco `career_agent`, usuário `career` / senha `career` (conforme `.env.example`).

### 3. Rodar o build gate (lint + typecheck + testes)

```bash
DATABASE_URL=postgresql+psycopg://career:career@localhost:5432/career_agent \
  .venv/bin/python -m ruff check . && \
  .venv/bin/python -m mypy src && \
  .venv/bin/python -m pytest -q
```

### 4. Iniciar a API local (com UI)

```bash
DATABASE_URL=postgresql+psycopg://career:career@localhost:5432/career_agent \
  .venv/bin/python -m uvicorn src.api.main:app --reload --port 8000
```

A UI fica disponível em `http://localhost:8000/` (e assets em `/ui/`).

## Variáveis de ambiente (`.env`)

| Variável | Padrão | Descrição |
|---|---|---|
| `APP_ENV` | `local` | ambiente |
| `WORKSPACE_ROOT` | `.workspace` | raiz do workspace local de dados |
| `UPLOAD_MAX_MB` | `10` | tamanho máximo de upload (PDF/DOCX) |
| `DATABASE_URL` | `postgresql+psycopg://career:career@localhost:5432/career_agent` | conexão Postgres local |
| `LLM_PROVIDER` | `mock` | provedor de LLM |
| `EMBEDDING_PROVIDER` | `mock` | provedor de embeddings |
| `TAVILY_API_KEY` | (vazio) | chave Tavily |
| `BRIGHTDATA_API_KEY` | (vazio) | chave Bright Data |
| `RADAR_API_KEY` | (vazio) | chave Radar de Empregos |
| `MATCHING_CONFIG_PATH` | `config/matching.yaml` | caminho do config de matching |

## Progresso das tasks (`.specs/features/ai-career-agent-mvp/tasks.md`)

Todas as 25 tasks do plano de execução foram implementadas:

- **Fase 1 (Fundação):** T1..T5 — scaffold, config/workspace, schemas, docker-compose Postgres, migrations + auditoria.
- **Fase 2 (Perfil):** T6..T9 — importador PDF/DOCX, extração sem invenção, versionamento Master Resume, exclusão local.
- **Fase 3 (Busca):** T10..T14 — contrato de fonte, 3 adapters, normalizador/dedup, verificador/analisador, repositório idempotente.
- **Fase 4 (Matching/Geração):** T15..T18 — matching explicável, RAG local, loader da skill, Resume Generator.
- **Fase 5 (Validação/Export/Workflow):** T19..T22 — Resume Validator, exportadores PDF/MD/DOCX, LangGraph com checkpoints, auditoria de skill/export.
- **Fase 6 (API/UI/Auditoria):** T23..T25 — API FastAPI local, UI web mínima, testes de guardrails de segurança e idempotência.

## Segurança e guardrails

- Workspace com bloqueio de path traversal e escrita fora da raiz.
- Busca de vagas recebe apenas filtros profissionais; nunca currículo completo nem PII do candidato.
- Conteúdo externo tratado como dado (prompt injection ignorado).
- Logs sanitizados sem PII/segredos; auditoria registra ator/ação/versão sem payload sensível.
- Exportação somente após aprovação humana explícita; sem candidatura automática.
- Skill `career_resume_optimizer` não busca, não altera o Master Resume, não gera arquivos.

## Licença da skill

A skill `career_resume_optimizer` é uma adaptação de `ats-resume-ai-skill` (Gustavo Barone) sob **CC BY-NC-SA 4.0**. Uso comercial ou distribuição fora dos termos exige autorização do titular dos direitos. Veja `skills/career_resume_optimizer/SKILL.md`.

## Critérios de aceite (MVP)

Documentados em `.specs/features/ai-career-agent-mvp/spec.md` (SC-001 a SC-007) e cobertos por testes automatizados em `tests/`.

---
Projeto desenvolvido localmente, sem servidor remoto nem deploy SaaS no escopo do MVP.