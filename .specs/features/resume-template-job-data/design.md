# Moldes de currículo e dados das vagas — Design

**Spec**: `.specs/features/resume-template-job-data/spec.md`
**Status**: Draft

---

## Architecture Overview

A mudança toca quatro camadas existentes, sem introduzir novo framework:

1. **Domínio e migração**: ampliar `Contact`, `ResumeContent` e `Job` e aplicar DDL aditivo idempotente em `init_db` para bancos locais existentes.
2. **Exportação**: uma estrutura única de currículo (`ResumeViewModel`) em `services/exporters/templates/` alimenta três exportadores (MD, DOCX, PDF) e a prévia do PDF real.
3. **Análise de vaga**: extrator determinístico por títulos como fallback do LLM, persistência do resultado por vaga, e extração de `requirements` na normalização.
4. **Origem e data**: normalizadores por fonte preenchem `publisher`, `published_at`, `date_precision`, `apply_url`; `job_repo.upsert` deixa de apagar datas e acumula plataformas/links.

```mermaid
graph TD
    Imp[profile_import.extract_text NFKC] --> Prof[CandidateProfile confirmado]
    Prof --> Gen[resume_generator + draft_flow]
    Gen --> VM[exporters/templates/ResumeViewModel]
    VM --> MD[md_exporter]
    VM --> DOCX[docx_exporter / anexo 1]
    VM --> PDF[pdf_exporter / anexo 2]
    PDF --> Prev[render_export_preview PDF real]
    Src[Adapters SerpAPI/Jooble/Radar/Tavily] --> Norm[job_normalizer + extratores de origem]
    Norm --> Upsert[job_repo.upsert]
    Upsert --> Anal[services/job_analysis_store + extrator por títulos]
    Anal --> Upsert
    Upsert --> Card[UI cartão da vaga]
```

**Onde as regras rodam.** Toda regra que muda o que o usuário vê (conteúdo do currículo, seleção de seções, precisão da data, frase do cartão, marcação "descrição parcial") roda em serviços Python sob `tests/`, nunca em `ui/app.js`. A UI apenas renderiza o payload já decidido pela API.

---

## Code Reuse Analysis

### Existing Components to Leverage

| Component | Location | How to Use |
| --- | --- | --- |
| `export_document`, `export_approved_draft` | `src/services/document_export.py`, `src/services/exporters/service.py` | Ponto de entrada único; delegar renderização aos novos exportadores |
| `export_md`, `export_docx` | `src/services/exporters/md_exporter.py`, `docx_exporter.py` | Substituir corpo por `ResumeViewModel`, sem mudar assinatura |
| `render_export_preview` | `src/services/exporters/service.py` | Para PDF, retornar bytes do próprio arquivo em vez de `_render_text_image` |
| `normalize_job` | `src/services/job_normalizer.py` | Adicionar extração de `requirements`, `publisher`, `published_at`, `date_precision`, `apply_url` |
| `JobRepository.upsert` | `src/infra/repositories/job_repo.py` | Preservar `published_at`, acumular plataformas/links, persistir análise |
| `analyze_job`, `build_llm` | `src/services/job_analyzer.py`, `src/infra/llm/provider.py` | Manter contrato `JobAnalysis`; adicionar resultado salvo e extrator determinístico |
| `init_db` | `src/infra/db/migrations/init_db.py` | Executar `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` após `create_all` |
| `classify_job_status` | `src/services/job_verification.py` | Reutilizar para não marcar Radar ativo sem evidência |

### Integration Points

| System | Integration Method |
| --- | --- |
| `jobs` table | Colunas novas anuláveis: `publisher`, `published_at`, `date_precision`, `apply_url`, `analysis_json`; mantém `raw_metadata_json` para compatibilidade |
| `profiles` table | `contact` e `payload_json` passam a conter `github`; `ResumeContent` ganha `soft_skills` no `content_json` dos drafts |
| `/api/jobs/analyze`, `/api/drafts/generate`, `/api/applications/approve` | Assinaturas preservadas; payload enriquecido |

---

## Components

### ResumeViewModel (estrutura única)

- **Purpose**: converter `ResumeDraft` + `CandidateProfile` confirmado em um modelo de apresentação único consumido por MD, DOCX e PDF.
- **Location**: `src/services/exporters/templates/model.py`
- **Interfaces**: `build_resume_view_model(draft: ResumeDraft, profile: CandidateProfile) -> ResumeViewModel`
- **Campos**: `full_name`, `phone`, `email`, `linkedin`, `github`, `target_role`, `summary`, `objective_levels`, `experiences`, `projects`, `education`, `courses` (de `certifications`), `skills`, `soft_skills`, `languages`, `github_links` (por projeto).
- **Regras**: não carrega `gaps` nem `keywords`; cada seção ausente fica `None`/lista vazia e é omitida pelo renderizador.
- **Reuses**: `domain.models.ResumeDraft`, `CandidateProfile`.

### DOCX exporter (anexo 1)

- **Purpose**: gerar DOCX monocoluna fiel a `anexo-1-curriculo-canva`.
- **Location**: `src/services/exporters/templates/docx_template.py`
- **Interfaces**: `render_docx(vm: ResumeViewModel, path: Path) -> Path`
- **Detalhes**: A4 (21×29,7 cm), margens 2 cm, Arial 11 pt; cabeçalho centralizado negrito+sublinhado; Objetivo com rótulo à esquerda, níveis em negrito e parágrafo centralizado; Formação com período em itálico; Cursos com traço; Projetos com link do GitHub; Habilidades técnicas e idiomas em linhas por `|`; interpessoais em marcadores. Ajuste de espaçamento para caber em ≤2 páginas.
- **Reuses**: `python-docx`.

### PDF exporter (anexo 2)

- **Purpose**: gerar PDF fiel a `anexo-2-modelo-word`.
- **Location**: `src/services/exporters/templates/pdf_template.py`
- **Interfaces**: `render_pdf(vm: ResumeViewModel, path: Path) -> Path`
- **Detalhes**: A4, margens 1,27 cm, fundo creme, linhas divisórias, três colunas; blocos Nome+cargo, Contato, Perfil, Formação (formação+cursos), Competências, Idiomas (no lugar de Hobbies), Experiência em 2 colunas ou Projetos quando não houver experiência; títulos em português. Fonte TrueType Unicode embutida (Libre Franklin; fallback DejaVuSans) via `fpdf.add_font`, eliminando `.encode("latin-1", "replace")`. Ajuste de espaçamento para ≤2 páginas.
- **Reuses**: `fpdf2`.

### Preview do PDF real

- **Purpose**: servir os bytes do PDF gerado na prévia.
- **Location**: `src/services/exporters/service.py` (`render_export_preview`)
- **Interfaces**: `render_export_preview(path: Path, fmt: str) -> bytes` — para `fmt == "pdf"`, retorna `path.read_bytes()`; para `docx`, mantém prévia textual.
- **Integration**: rota `/preview` existente passa `Content-Type: application/pdf` quando o PDF é servido; `ui/app.js` usa `<iframe>`/`object` para PDF e `<img>` para os demais.

### Job origin normalizer

- **Purpose**: extrair `publisher`, `published_at` real, `date_precision`, `apply_url` e `requirements` de cada adapter.
- **Location**: `src/services/job_origin.py` + extensão de `src/services/job_normalizer.py`
- **Interfaces**: `extract_job_origin(result: JobSourceResult, *, collected_at: datetime) -> JobOrigin`; `extract_requirements(description: str | None) -> list[str]`
- **Regras por fonte**: SerpAPI (`via`/`apply_options`, datas relativas convertidas a partir de `collected_at` com `approximate`, link do site da empresa preferido); Jooble (`source_site`, `updated` → `updated` / "atualizada em", `partial_description`); Radar (`source`, `published_at` validado ISO, separar captura); Tavily (domínio do link, sem data → `não informada`).

### Job analysis store + extrator determinístico

- **Purpose**: extrair responsabilidades/requisitos só do texto da vaga, salvar e reaproveitar.
- **Location**: `src/services/job_analysis_store.py` (novo) + `src/services/job_analyzer.py`
- **Interfaces**: `extract_from_headings(text: str) -> JobAnalysis`; `get_or_analyze_job(...) -> JobAnalysis`
- **Regras**: cada item carrega `source_excerpt`; sem LLM e sem títulos reconhecíveis → `responsibilities: []` + flag `available: false` ("análise indisponível"); nunca emitir "Perform {cargo} responsibilities"; cache invalidado quando `description` muda.

---

## Data Models

### `Contact` (ampliar)

```python
full_name: str | None
email: str | None
phone: str | None
location: str | None
linkedin: str | None
github: str | None   # novo
```

### `ResumeContent` (ampliar)

```python
target_role, summary, experiences, projects, skills,
education, certifications, languages, keywords   # existentes
soft_skills: list[str] = []                       # novo
```

### `Job` (ampliar; mudança na tabela `jobs`)

```python
company, location, description, requirements, status, dedupe_key, raw_metadata  # existentes
publisher: str | None = None                       # novo (plataforma)
published_at: datetime | None = None               # novo (data real; substitui computed_field)
date_precision: Literal["exact", "approximate", "updated"] | None = None
apply_url: str | None = None
analysis_json: dict | None = None
# raw_metadata preserva: sources (lista), publishers/links acumulados, partial_description
```

**Relacionamentos**: `publisher` ≠ `source` ≠ `company`. `published_at` é a data real da vaga; `collected_at` é a data de coleta. Migração aditiva lê `raw_metadata_json["posted_at"]` das linhas existentes para preencher `published_at` quando interpretável.

### `JobAnalysis` (ampliar)

```python
role, company, location, seniority, responsibilities, required_skills, nice_to_have  # existentes
available: bool = True
evidence: dict[str, list[str]] = {}   # item -> trecho de origem
```

---

## Error Handling Strategy

| Error Scenario | Handling | User Impact |
| --- | --- | --- |
| Sem `GROQ_API_KEY` ou chamada falha | Extrator por títulos; se nada encontrado, `available=False`, `responsibilities=[]` | "análise indisponível" ou "não informado" |
| Fonte sem dados de data | `published_at=None`, `date_precision=None` | "não informada" |
| `posted_at` vazio em nova busca | `upsert` preserva `published_at` existente | data não desaparece |
| Texto com ligaduras/`?` | NFKC na importação; fonte TrueType Unicode no PDF | busca por palavras-chave e PDF íntegros |
| Conteúdo excede 2 páginas | Reduz espaçamento/fonte do template; nunca corta texto | arquivo completo dentro do limite |
| Migração em banco existente | `ADD COLUMN IF NOT EXISTS`, idempotente | sem perda de dados |

---

## Risks & Concerns

| Concern | Location (file:line) | Impact | Mitigation |
| --- | --- | --- | --- |
| `Base.metadata.create_all` não altera tabelas existentes | `src/infra/db/migrations/init_db.py:10` | Colunas novas ausentes em bancos locais antigos | DDL aditivo idempotente executado no `init_db` e no startup da API |
| `_write_pdf` força Latin-1 | `src/services/document_export.py:97` | "?" em caracteres Unicode e travessão | Remover encode; usar `add_font` TrueType Unicode |
| `raw_metadata["posted_at"]` sobrescreve merged no `upsert` | `src/infra/repositories/job_repo.py:22` | Data já salva é apagada por valor vazio | Preencher `published_at` só quando não nulo; não sobrescrever com vazio |
| `Job.published_at` era `computed_field` | `src/domain/models.py:93` | Conflito com coluna real de mesmo nome | Remover `computed_field`; expor campo persistido |
| Fonte Libre Franklin pode não estar instalada | ambiente | PDF sem fonte desejada | Bundling de TTF livre ou fallback DejaVuSans Unicode, com teste de glifos |
| Prévia PDF redesenha texto como imagem | `src/services/exporters/service.py:75` | Prévia não corresponde ao arquivo | Servir bytes reais do PDF; atualizar `test_ui_smoke.py` |

---

## Tech Decisions

| Decision | Choice | Rationale |
| --- | --- | --- |
| Migração | DDL aditivo idempotente em `init_db`, sem Alembic | Projeto não usa Alembic; mantém compatibilidade com bancos locais |
| Fonte PDF | Libre Franklin (livre); fallback DejaVuSans TrueType | Substitui Franklin Gothic Book proprietária sem perder Unicode |
| Estrutura de currículo | `ResumeViewModel` único em `services/exporters/templates/` | RF-20/RNF-07: mesmo conteúdo aprovado nos três formatos |
| Cache de análise | `analysis_json` na tabela `jobs`, invalidado por mudança de `description` | Evita recomputar a cada clique/geração |
| Regras de apresentação | Serviços Python, não `ui/app.js` | Critério 6 do skill: regras ficam em camada alcançável por testes |
