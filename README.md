# Jobrenix

Jobrenix é um agente local de IA para busca de vagas e personalização de currículos (ATS-friendly), com execução totalmente local, aprovação humana antes da exportação e proteção de dados.

## O que faz

- Importa e estrutura o currículo do usuário (PDF/DOCX) como **Master Resume** versionado, sem inventar dados.
- Busca vagas em fontes autorizadas (SerpAPI descritivo, Jooble rápido, Radar de Empregos público, Tavily) com normalização, deduplicação e estado de verificação.
- Avalia compatibilidade vaga × perfil com **matching explicável** (correspondências, lacunas, justificativas), sem score de probabilidade de contratação.
- Gera rascunho de currículo direcionado à vaga com Groq (GPT OSS 20B/120B) e a skill interna `career_resume_optimizer`, com rastreio de evidências e lacunas separadas.
- Faz RAG local com embeddings reais (FastEmbed, modelo multilíngue gratuito, sem chave) para recuperar evidências relevantes do perfil.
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
jobrenix/
├── pyproject.toml
├── docker-compose.yml            # Postgres + pgvector local
├── .env.example                  # variáveis de ambiente
├── config/matching.yaml          # pesos/limiares de matching
├── docs/requisitos.md            # baseline de requisitos (RF/G/RNF)
├── .specs/features/jobrenix-mvp/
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

Inicialize o schema explicitamente ou deixe a API inicializar no startup:

```bash
DATABASE_URL=postgresql+psycopg://career:career@localhost:5432/career_agent \
  .venv/bin/python -m cli init-db
```

### 3. Rodar o build gate (lint + typecheck + testes)

Os testes de integração esvaziam tabelas. Crie um banco exclusivo para eles
com `docker compose exec postgres createdb -U career career_agent_test` na primeira execução.

```bash
.venv/bin/python -m ruff check src tests && \
  .venv/bin/python -m mypy && \
  DATABASE_URL=postgresql+psycopg://career:career@localhost:5432/career_agent_test \
  .venv/bin/python -m pytest -q
```

### 4. Iniciar a API local (com UI)

```bash
DATABASE_URL=postgresql+psycopg://career:career@localhost:5432/career_agent \
  .venv/bin/python -m uvicorn src.api.main:app --reload --port 8000
```

A UI fica disponível em `http://localhost:8000/` (e assets em `/ui/`).

### Fluxo funcional (API)

1. `POST /api/profiles/import` (somente upload multipart do arquivo PDF/DOCX no campo `file`) extrai perfil, cria evidências e persiste uma versão não confirmada.
2. `POST /api/profiles/{profile_id}/confirm` confirma o Master Resume usado na geração.
3. `POST /api/jobs/discover` consulta as fontes configuradas, normaliza/dedup/upserta vagas e reporta status por fonte.
4. `POST /api/drafts/generate` gera rascunho com a skill versionada, executa analyzer/matching/RAG e valida o conteúdo.
5. `POST /api/drafts/validate` revalida o rascunho persistido; `GET /api/drafts/{draft_id}` consulta estado, evidências e exports.
6. `POST /api/applications/approve` exige validação aprovada e só então exporta PDF, MD e DOCX da mesma versão.
7. `POST /api/applications/save` e `GET /api/applications/list` gerenciam o status manual das oportunidades.

O Radar de Empregos é público e não exige chave: o adapter consulta `https://radardeempregos.com/api/portal/jobs` (com detalhe em `/api/portal/jobs/{id}`) e respeita o rate limit recomendado de 2 rps. SerpAPI (Google Jobs, descrições ricas) e Jooble (busca rápida, snippet) são opcionais por chave; sem credenciais são reportadas como `skipped` e a busca retorna resultados parciais sem derrubar o fluxo. Resultados de Jooble/SerpAPI são deduplicados por URL e por conteúdo (mesma vaga em fontes diferentes vira um registro, preservando a descrição mais completa).

Sem `GROQ_API_KEY`, o provedor de LLM usa o mock determinístico local, mantendo o fluxo utilizável após clonar o repositório. Os embeddings rodam localmente via FastEmbed (modelo `paraphrase-multilingual-MiniLM-L12-v2`, 384 dims, bom para PT/EN) e são baixados automaticamente no primeiro uso. A autenticação é genérica/local (`LOCAL_WORKSPACE_ID=default`); não há login remoto ou tenant hoje — basta executar no próprio dispositivo.

## Variáveis de ambiente (`.env`)

| Variável | Padrão | Descrição |
|---|---|---|
| `APP_ENV` | `local` | ambiente |
| `WORKSPACE_ROOT` | `.workspace` | raiz do workspace local de dados |
| `UPLOAD_MAX_MB` | `10` | tamanho máximo de upload (PDF/DOCX) |
| `DATABASE_URL` | `postgresql+psycopg://career:career@localhost:5432/career_agent` | conexão Postgres local |
| `LOCAL_WORKSPACE_ID` | `default` | identificador local genérico do workspace |
| `LLM_PROVIDER` | `groq` | provedor de LLM (`groq` com fallback para mock sem chave) |
| `GROQ_API_KEY` | (vazio) | chave da API Groq |
| `GROQ_MODEL` | `openai/gpt-oss-20b` | modelo Groq (aceita `openai/gpt-oss-120b`) |
| `GROQ_BASE_URL` | `https://api.groq.com/openai/v1` | base OpenAI-compatible da Groq |
| `EMBEDDING_PROVIDER` | `fastembed` | provedor de embeddings local (`fastembed`) |
| `EMBEDDING_MODEL` | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` | modelo de embedding local (download no primeiro uso) |
| `TAVILY_API_KEY` | (vazio) | chave Tavily (opcional) |
| `JOOBLE_API_KEY` | (vazio) | chave Jooble (busca rápida, válida apenas no domínio regional em que foi emitida) |
| `JOOBLE_DOMAIN` | `br.jooble.org` | domínio regional do Jooble usado na chamada (`jooble.org`, `uk.jooble.org`, etc.) |
| `SERPAPI_API_KEY` | (vazio) | chave SerpAPI Google Jobs (descrições ricas) |
| `SERPAPI_GL` | `br` | país do SerpAPI |
| `SERPAPI_HL` | `pt` | idioma do SerpAPI |

| `RADAR_BASE_URL` | `https://radardeempregos.com` | base pública do Radar de Empregos (sem chave) |
| `MATCHING_CONFIG_PATH` | `config/matching.yaml` | caminho do config de matching |

## Progresso das tasks (`.specs/features/jobrenix-mvp/tasks.md`)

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

Documentados em `.specs/features/jobrenix-mvp/spec.md` (SC-001 a SC-007) e cobertos por testes automatizados em `tests/`.

---
Projeto desenvolvido localmente, sem servidor remoto nem deploy SaaS no escopo do MVP.

### Segurança da API local

A interface é servida pela própria API. Use `http://localhost:8000` ou `http://127.0.0.1:8000`. A API aceita apenas esses hosts e rejeita requisições de alteração com Origin diferente da interface. Clientes locais sem Origin continuam suportados. A importação aceita somente upload multipart.

### Serviço independente de vagas

Defina `JOB_SERVICE_API_KEY` com uma chave aleatória e
`JOB_SERVICE_DATABASE_PASSWORD` com uma senha própria. A API local do Jobrenix
usa a mesma `JOB_SERVICE_API_KEY` e `JOB_SERVICE_BASE_URL=http://127.0.0.1:8001`.
Inicie o serviço e seu banco dedicado com `docker compose --profile jobs up -d job-service`.
O serviço usa a porta local 8001 e guarda as vagas no banco `job_service`.

Para copiar vagas existentes, execute explicitamente
`PYTHONPATH=services python -m job_service.migrate --source-url ... --destination-url ...`
com URLs de bancos distintos. A cópia lê a origem em transação somente leitura,
preserva IDs e workspaces e recusa conflitos no destino. Teste primeiro com
bancos isolados. A migração do banco real exige autorização específica.
