# AI Career Agent MVP Design

**Spec**: `.specs/features/ai-career-agent-mvp/spec.md`
**Status**: Approved
**Approved**: 2026-12-17 - user: "Specs aprovadas, a partir daqui comece a executar as tasks, bora"

---

## Architecture Overview

Aplicação local (sem servidor remoto) com UI web mínima servida localmente e backend local em FastAPI. O LangGraph orquestra o fluxo ponta a ponta com nós determinísticos para análise/validação/persistência; o LLM é usado apenas onde há síntese/redação (extração assistida, geração de rascunho) sob schemas Pydantic e guardrails. Dados ficam em workspace local do usuário; PostgreSQL+pgvector roda em Docker local quando a persistência vetorial/relacional for habilitada (default do MVP). Segredos vêm de `.env` local/secret store do SO, nunca do frontend.

```mermaid
flowchart TD
    U[Usuário local] --> UI[UI Web local]
    UI --> API[FastAPI local]
    API --> G[LangGraph Orchestrator]
    G --> PM[Profile Manager]
    G --> JS[Job Search]
    G --> JA[Job Analyzer]
    G --> ME[Job Matching Engine]
    G --> RAG[Candidate RAG]
    G --> RG[Resume Generator + skill career_resume_optimizer]
    G --> RV[Resume Validator]
    G --> EX[Document Generators]
    JS --> T[Tavily]
    JS --> B[Bright Data]
    JS --> RE[Radar de Empregos]
    PM --> DB[(PostgreSQL+pgvector Docker local)]
    JS --> DB
    JA --> DB
    ME --> DB
    RAG --> DB
    RG --> DB
    RV --> DB
    EX --> FS[(Workspace local privado)]
    API --> FS
    API --> DB
```

```mermaid
sequenceDiagram
    participant U as Usuário
    participant UI as UI local
    participant API as FastAPI
    participant G as LangGraph
    participant S as Search Tools
    participant L as LLM
    participant V as Validator
    participant FS as Storage local

    U->>UI: Importa perfil / busca vaga
    UI->>API: Requisição local
    API->>G: Inicia run (checkpoint)
    G->>S: Busca vagas (filtros mínimos)
    S-->>G: Resultados normalizados
    G->>L: Analisar/matching/gerar rascunho (dados estruturados)
    L-->>G: Saída schema-validada
    G->>V: Validação factual/evidências/schema
    V-->>G: Aprovado para revisão / bloqueado
    G-->>UI: Rascunho + lacunas + justificativas
    U->>UI: Aprova explicitamente
    UI->>API: Exportar versão aprovada
    API->>FS: PDF/MD/DOCX (mesma versão)
    API-->>UI: Metadados + caminhos locais
```

---

## Code Reuse Analysis

### Existing Components to Leverage

| Component | Location | How to Use |
| --- | --- | --- |
| Baseline de requisitos | `docs/requisitos.md` | Fonte de verdade dos RF/G/RNF/CA; não duplicar regras. |
| Spec aprovada | `.specs/features/ai-career-agent-mvp/spec.md` | Contrato de comportamento/aceite; critérios viram testes. |
| (nenhum código existente) | - | Projeto greenfield; criar estrutura mínima. |

### Integration Points

| System | Integration Method |
| --- | --- |
| Tavily / Bright Data / Radar de Empregos | Adapters por interface `JobSource` com timeout/retry/backoff, validação de entrada/saída e sanitização de logs. |
| LLM/Embeddings | Adapter `LLMProvider`/`EmbeddingProvider`; provider configurável por env; respostas validadas por Pydantic. |
| PostgreSQL+pgvector (Docker) | Repositórios tipados; migrations; busca vetorial só para trechos do Candidate RAG. |
| Filesystem local | `WorkspaceStorage` com raiz fixa, paths normalizados, bloqueio de traversal e metadados/hash. |

---

## Components

### Workspace & Config
- **Purpose**: Resolver workspace local, config, segredos e limites operacionais.
- **Location**: `src/core/config.py`, `src/core/workspace.py`
- **Interfaces**:
  - `load_settings() -> Settings` - carrega env/config local (pydantic-settings).
  - `resolve_workspace(path|default) -> WorkspaceContext` - raiz permitida e paths derivados.
  - `enforce_workspace_path(workspace, path) -> Path` - bloqueia traversal/fora da raiz.
- **Dependencies**: filesystem, env.
- **Reuses**: padrão adapter/config.

### Domain Schemas
- **Purpose**: Contratos tipados do domínio e das tools/LLM.
- **Location**: `src/domain/*.py`
- **Interfaces**: modelos Pydantic (`CandidateProfile`, `Job`, `MatchAssessment`, `ResumeDraft`, `ExportedDocument`, `ApplicationRecord`, `ToolExecution`, `SkillExecution`).
- **Dependencies**: pydantic.
- **Reuses**: RF/RNF/G como campos obrigatórios (proveniência, evidências, versão).

### Persistence Layer
- **Purpose**: Persistir entidades, versões, checkpoints e auditoria no workspace.
- **Location**: `src/infra/db/*`, `src/infra/repositories/*`, `docker-compose.yml`
- **Interfaces**:
  - `CandidateRepository.save_profile(profile) -> CandidateProfileVersion`
  - `JobRepository.upsert_normalized(job) -> Job`
  - `DraftRepository.save_draft(draft) -> ResumeDraft`
  - `CheckpointStore.save/load(run_id)`
- **Dependencies**: PostgreSQL+pgvector (Docker), SQLAlchemy/SQLModel ou psycopg + migrations.
- **Reuses**: chaves de dedupe/idempotência.

### Job Source Adapters
- **Purpose**: Buscar vagas em fontes autorizadas com contrato comum.
- **Location**: `src/infra/sources/{tavily,brightdata,radar}.py`, `src/infra/sources/base.py`
- **Interfaces**:
  - `search(query: JobSearchQuery) -> list[JobSourceResult]`
  - `health/configured() -> SourceStatus`
- **Dependencies**: HTTP client, segredos locais.
- **Reuses**: `ToolExecution` logging sanitizado.

### Job Normalizer/Deduper/Analyzer
- **Purpose**: Normalizar, deduplicar, classificar verificação e extrair análise estruturada.
- **Location**: `src/services/job_{normalizer,deduper,analyzer}.py`
- **Interfaces**:
  - `normalize(result, source) -> Job`
  - `dedupe(jobs) -> list[Job]` (regra no domínio/serviço, testável)
  - `analyze(job_text) -> JobAnalysis` (LLM + schema)
- **Dependencies**: schemas, LLM adapter.
- **Reuses**: regras RF-09/10/11.

### Matching Engine
- **Purpose**: Comparar requisitos x evidências com score explicável.
- **Location**: `src/services/matching.py`
- **Interfaces**:
  - `assess(profile, job_analysis, config) -> MatchAssessment`
- **Dependencies**: config de pesos/limiares, evidências.
- **Reuses**: sem score como probabilidade (regra fixa).

### Candidate RAG
- **Purpose**: Recuperar trechos relevantes do perfil/evidências para geração.
- **Location**: `src/services/rag.py`, `src/infra/embeddings/*`
- **Interfaces**:
  - `index_profile(profile_version)`
  - `retrieve(profile_version, job_analysis, k) -> list[EvidenceSnippet]`
- **Dependencies**: embeddings adapter, pgvector.
- **Reuses**: apenas dados do próprio workspace.

### Resume Generator (skill-driven)
- **Purpose**: Gerar rascunho estruturado aplicando `career_resume_optimizer`.
- **Location**: `src/services/resume_generator.py`, `skills/career_resume_optimizer/SKILL.md`
- **Interfaces**:
  - `generate(profile, job, analysis, snippets, skill_ref) -> ResumeDraft`
- **Dependencies**: LLM adapter, skill loader/version hash, schemas.
- **Reuses**: skill versionada; saída validada por schema.

### Resume Validator
- **Purpose**: Bloquear inconsistências, afirmações sem evidência e schema inválido.
- **Location**: `src/services/resume_validator.py`
- **Interfaces**:
  - `validate(draft, profile, evidences) -> ValidationResult`
- **Dependencies**: schemas, regras determinísticas.
- **Reuses**: evidências/versões existentes.

### Document Exporters
- **Purpose**: Gerar PDF/MD/DOCX da mesma versão aprovada.
- **Location**: `src/services/exporters/{pdf,md,docx}.py`
- **Interfaces**:
  - `render(draft, template) -> bytes|str`
  - `export_all(approved_draft) -> list[ExportedDocument]`
- **Dependencies**: renderer libs (WeasyPrint/ReportLab para PDF; python-docx para DOCX), storage.
- **Reuses**: conteúdo canônico único.

### LangGraph Workflow
- **Purpose**: Orquestrar nós, checkpoints e retomada idempotente.
- **Location**: `src/workflow/graph.py`, `src/workflow/nodes/*`
- **Interfaces**:
  - `run_search(...)`, `run_generation(...)`, `resume_run(run_id)`
- **Dependencies**: LangGraph, repositories, services.
- **Reuses**: IDs determinísticos para dedupe/idempotência.

### Local API + Minimal UI
- **Purpose**: Interface de apoio local para operar o fluxo.
- **Location**: `src/api/*`, `ui/*` (ou `src/ui/*` estático simples)
- **Interfaces**: endpoints locais para perfil, busca, análise, geração, aprovação, exportação, aplicações, exclusão.
- **Dependencies**: FastAPI, HTML/JS mínimo.
- **Reuses**: schemas do domínio.

---

## Data Models (if applicable)

### CandidateProfile (resumo)
```python
class CandidateProfile(BaseModel):
    id: str
    version: int
    confirmed: bool
    contact: Contact
    summary: str | None = None
    experiences: list[Experience] = []
    education: list[Education] = []
    projects: list[Project] = []
    skills: list[str] = []
    languages: list[str] = []
    certifications: list[str] = []
```

### CandidateEvidence
```python
class CandidateEvidence(BaseModel):
    id: str
    profile_version: int
    claim: str
    source_type: Literal["resume","user_answer","project","certificate","integration"]
    source_ref: str
    verified: bool
```

### Job
```python
class Job(BaseModel):
    id: str
    source: str
    source_url: str
    collected_at: datetime
    title: str
    company: str | None
    location: str | None
    status: Literal["active","expired","unverified"]
    dedupe_key: str
    raw_metadata: dict[str, Any]
```

### ResumeDraft / ExportedDocument
```python
class ResumeDraft(BaseModel):
    id: str
    profile_version: int
    job_id: str
    skill_name: str
    skill_version_hash: str
    content: ResumeContent
    evidence_refs: list[str]
    gaps: list[str]
    validation_status: Literal["pending","valid","invalid"]
    approved: bool

class ExportedDocument(BaseModel):
    id: str
    draft_id: str
    format: Literal["pdf","md","docx"]
    path: str
    sha256: str
    created_at: datetime
```

**Relationships**: Profile 1-N Evidence/ResumeDraft; Job 1-N MatchAssessment/ResumeDraft/ApplicationRecord; ResumeDraft 1-N ExportedDocument; todas as entidades pertencem a um `workspace_id`.

---

## Where Rules Run (testable)

- **Normalização/deduplicação/classificação de vaga, matching, validação factual, idempotência e bloqueio de exportação**: serviços de domínio (Python) com testes unitários/integração de serviço.
- **Filtragem/ordenação/contagem de vagas, histórico e aplicações na UI**: API local entrega dados já filtrados/ordenados/paginados e contagens; UI apenas renderiza. Testes de API cobrem query params.
- **Persistência/constraints (dedupe, versão, workspace)**: repositório/DB com testes de integração.

---

## Error Handling Strategy

| Error Scenario | Handling | User Impact |
| --- | --- | --- |
| Upload inválido/MIME/tamanho/traversal | Rejeitar antes de processar; log sanitizado | Erro claro, nenhum dado parcial salvo |
| Fonte de busca falha/sem credencial/schema inválido | Isolar por adapter, timeout/retry, marcar indisponível | Resultado parcial com aviso por fonte |
| LLM retorna JSON inválido | Validar Pydantic; retry limitado; falha controlada | Mensagem de erro e opção de reexecutar etapa |
| Afirmação sem evidência / conflito factual | Validator bloqueia aprovação/exportação | Lacuna/conflito exibido para correção |
| Exportação falha | Não marcar como concluída; manter draft aprovado | Erro por formato; outros não duplicam |
| Interrupção de run | Checkpoint + IDs determinísticos | Retomada segura sem duplicatas |

---

## Risks & Concerns

| Concern | Location (file:line) | Impact | Mitigation |
| --- | --- | --- | --- |
| Alucinação do LLM em extração/geração | `src/services/resume_generator.py` (novo) | Currículo com fato falso | Skill + schema Pydantic + validator de evidências + aprovação humana; testes de fixture. |
| Prompt injection em conteúdo de vaga | `src/infra/sources/*` + `src/services/job_analyzer.py` | Mudança de comportamento/exfiltração | Conteúdo externo como dado; prompts com delimitadores; sem tool de envio; filtros de destino/ação. |
| Deduplicação incorreta | `src/services/job_deduper.py` | Perda/duplicação de oportunidades | Chave determinística + testes com colisões/near-duplicates. |
| Vazamento de PII em logs/telemetria | `src/core/logging.py` | Exposição de dados sensíveis | Redaction, campos permitidos, sem payload completo. |
| Path traversal em export/upload | `src/core/workspace.py` | Escrita/leitura fora do workspace | `resolve()` + raiz enforced + testes de ataque. |
| Inconsistência entre PDF/MD/DOCX | `src/services/exporters/*` | Usuário envia versões diferentes | Modelo canônico único + teste de equivalência semântica + mesmo `draft_id`. |
| Dependência Docker indisponível | `docker-compose.yml`/db | Setup local falha | Mensagem clara + healthcheck + opção SQLite apenas para dev/test documentada (não default de aceite vetorial). |

---

## Tech Decisions (only non-obvious ones)

| Decision | Choice | Rationale |
| --- | --- | --- |
| Execução local-only | FastAPI + UI local, sem cloud obrigatória | Restrição do usuário; reduz superfície de dados. |
| Orquestração | LangGraph com nós determinísticos | Checkpoints, retomada e separação clara de responsabilidades (RF-22). |
| Persistência default | PostgreSQL+pgvector em Docker | Atende busca vetorial/RAG e consistência; local por Docker. |
| Matching config | Arquivo/env local (`config/matching.yaml` ou env) | Decisão A-007; sem UI de ajuste no MVP. |
| Skill de currículo | `skills/career_resume_optimizer/SKILL.md` versionada + hash | RF-25/31, G-20/21; rastreabilidade. |
| Regras de negócio | Serviços de domínio testáveis, não no frontend | “Where rules run”; validação determinística. |
| Exportação | Conteúdo canônico → renderizadores PDF/MD/DOCX | RNF-07 mesma versão/conteúdo. |
