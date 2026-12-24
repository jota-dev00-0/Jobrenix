# Moldes de currículo e dados das vagas — Specification

**Approved**: 2026-12-23 - user: "OK, aprovada"

## Problem Statement

A exportação do Jobrenix não serve como currículo: omite nome, contato, formação, cursos e idiomas, imprime lacunas internas ("Gaps (no evidence)", "Keywords") no arquivo e troca caracteres Unicode por "?". Na análise de vagas, sem chave Groq ou em caso de falha, o sistema inventa responsabilidades ("Perform {cargo} responsibilities"), nunca preenche `job.requirements`, refaz a análise a cada clique e confunde plataforma de publicação com fonte de coleta. Esta spec corrige o conteúdo antes de aplicar os moldes visuais e torna confiáveis os dados de origem e data das vagas.

## Goals

- [ ] Exportar currículo completo (nome, contato, experiência, projetos, formação, cursos, habilidades, habilidades interpessoais e idiomas) em PDF, MD e DOCX, sem lacunas, keywords nem caracteres "?".
- [ ] Gerar DOCX fiel ao anexo 1 e PDF fiel ao anexo 2, em A4, priorizando 1 página e aceitando até 2, sem texto cortado para 0, 3 e 6 projetos.
- [ ] Exibir só responsabilidades e requisitos presentes na descrição original da vaga, com análise persistida e reaproveitada, e "análise indisponível" quando não houver dados.
- [ ] Distinguir empresa contratante, plataforma de publicação e fonte de coleta, com data real ou "não informada" que sobreviva a uma nova busca.
- [ ] Migrar a tabela `jobs` e o schema de perfil/currículo preservando bancos locais existentes.

## Out of Scope

Explicitamente excluído. Documentado para prevenir expansão de escopo.

| Feature | Reason |
| --- | --- |
| Correção do currículo-pessoal de origem ("boas praticas de bom", "inteiramete") | O texto é editado pelo usuário no arquivo-fonte; a importação copia como está (nota final do doc). |
| Versionar o arquivo do modelo Word/PDF ou o currículo pessoal no repositório público | `docs/melhorias-moldes-dados.md` ("Como implementar"); o desenho é recriado em código. |
| Candidatura automática, envio externo ou login remoto | Fora do produto local (`.specs/features/jobrenix-mvp/spec.md`). |
| Trocar o formato de saída para A3 ou Carta | Decisão AD-002: A4 nos dois formatos. |
| Novo framework de UI ou telas de candidaturas/exclusão | Fora desta spec; ver `.specs/features/ui-usability-improvements/spec.md`. |

---

## Assumptions & Open Questions

Toda ambiguidade foi resolvida por decisão do usuário ou registrada com default explícito.

| ID | Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- | --- |
| A-001 | Escopo e cruzamento dos moldes | DOCX segue anexo 1 (PDF/Canva); PDF segue anexo 2 (Word). Spec única para P0+P1. | Decisão do usuário ("primeiro molde = word/docx, segundo molde = pdf", "mantenha uma spec unica") e AD-001. | y (usuário) |
| A-002 | Página e paginação | A4 nos dois formatos; priorizar 1 página, aceitar até 2; sem texto cortado. | Decisão do usuário ("priorize deixar 1 pagina, mas ate 2 paginas sim") e AD-002. | y (usuário) |
| A-003 | Mapeamento de blocos do PDF | "Idiomas" no lugar de "Hobbies"; "Projetos" no lugar de "Experiência" quando não houver experiência profissional. | Decisão do usuário ("Sim, com certeza") e AD-003. | y (usuário) |
| A-004 | Referências visuais | Capturas disponibilizadas em `docs/visual-refs` e copiadas para `captures/`; anexo 1 = PDF/Canva, anexo 2 = Word. | Decisão do usuário ("coloquei eles em /docs/visual-refs"). | y (usuário) |
| A-005 | Fonte do PDF | Libre Franklin (livre), no lugar de Franklin Gothic Book (proprietária), com conferência visual no Word. | Prescrito em `docs/melhorias-moldes-dados.md` e AD-004. | y (doc) |
| A-006 | Estrutura única de currículo | Uma estrutura compartilhada em `services/exporters/templates/` consumida pelos três exportadores; DOCX com `python-docx`, PDF com `fpdf2`; desenho recriado em código. | Prescrito em `docs/melhorias-moldes-dados.md` ("Como implementar"). | y (doc) |
| A-007 | Migração do banco | Migração aditiva via `init_db`/DDL idempotente: novas colunas anuláveis em `jobs` e `profiles`, sem Alembic; dados existentes preservados e preenchidos sob demanda. | Projeto não usa Alembic; `Base.metadata.create_all` não altera tabelas existentes, então colunas novas exigem `ALTER TABLE ... ADD COLUMN IF NOT EXISTS`. | y (default técnico) |
| A-008 | Campo de GitHub no perfil | Adicionar `github` a `Contact` e a `ResumeContent`, além de `soft_skills` (habilidades interpessoais) separadas de `skills`. | Doc pede LinkedIn e GitHub no currículo e campo próprio para habilidades interpessoais. | y (doc) |
| A-009 | Ausência de IA ou de dado | Análise indisponível retorna `responsibilities: []` e aviso "análise indisponível"; campo de vaga ausente aparece como "não informado"; empresa ausente como "empresa não informada", nunca deduzida pelo domínio. | Prescrito em `docs/melhorias-moldes-dados.md`. | y (doc) |
| A-010 | Extração sem chave de IA | Extrator determinístico por títulos ("Responsabilidades", "Requisitos", "Diferenciais") para anúncios estruturados; cada item mantém o trecho de origem. | Prescrito em `docs/melhorias-moldes-dados.md`. | y (doc) |
| A-011 | Persistência da análise | Resultado da análise é salvo por vaga e reaproveitado até que a descrição mude; o detalhe do Radar é buscado sob demanda ao abrir a vaga. | Prescrito em `docs/melhorias-moldes-dados.md`. | y (doc) |
| A-012 | Prévia e ATS | Na prévia, mostrar o PDF real em vez de texto redesenhado como imagem; recomendar DOCX em candidaturas ATS porque colunas do PDF podem ser lidas fora de ordem (RF-27). | Prescrito em `docs/melhorias-moldes-dados.md`. | y (doc) |

**Open questions:** none - all resolved or logged above.

## Sources

- `docs/melhorias-moldes-dados.md` (23/12/2026) - binding para escopo, prioridades P0/P1, regras de conteúdo, de análise e de origem/data.
- `![Anexo 1 - curriculo Canva](captures/anexo-1-curriculo-canva.png) - binding - molde visual do DOCX; arquivo original em `captures/Curriculo112026Sanitizado.pdf``
- `![Anexo 2 - modelo Word](captures/anexo-2-modelo-word.png) - binding - molde visual do PDF; arquivo original em `captures/TFe809680f-ff89-46ad-aadf-daa1ded6b20aa61a7c8e_wac-72934e574376.docx``
- `docs/requisitos.md`, `.specs/features/jobrenix-mvp/spec.md` - baseline (RF-11, RF-20, RF-27, RNF-07).

## Differences from the source

Adaptações deliberadas em relação aos arquivos-visuais de referência (capturas), todas decididas pelo usuário e registradas em `.specs/STATE.md`.

| Diferença em relação à captura | Decisão | Confirmed? |
| --- | --- | --- |
| Cartões gráficos de GitHub, níveis fixos e projetos com experiência | Links textuais, níveis reais do perfil e todos os projetos | y — user: "Sim, manter essas adaptações" |
| Anexo 1 é A3 e anexo 2 é Carta; saída em A4 nos dois formatos, até 2 páginas | A4 com até 2 páginas, priorizando 1 | y (AD-002) |
| Anexo 1 usa texto de 12–13 pt e o contato foi sanitizado (ausente) | Incluir contato do perfil; texto de 11 pt, margens de 2 cm | y (AD-001, AD-002) |
| Anexo 2 declara Franklin Gothic Book (proprietária), fundo creme e 3 colunas para um modelo de médico (GP) | Libre Franklin (livre), fundo creme, linhas divisórias, 3 colunas e margens de 1,27 cm, títulos em português | y (AD-003, AD-004) |
| Anexo 2 traz "Hobbies" e "WORK EXPERIENCE" | "Idiomas" no lugar de "Hobbies"; "Projetos" no lugar de "Experiência" quando não houver experiência | y (AD-003) |

---

## User Stories

### P0: Conteúdo do currículo completo e sem dados internos ⭐ MVP

**User Story**: Como candidato, quero que os arquivos exportados contenham meus dados reais completos e nenhum texto interno, para usar o currículo diretamente em candidaturas.

**Why P0**: Corrigir o conteúdo vem antes de aplicar os moldes; hoje o arquivo não serve como currículo.

**Acceptance Criteria**:

1. The `ResumeContent` model SHALL include `full_name`, `phone`, `email`, `linkedin`, `github` e `soft_skills`, derivados do `CandidateProfile` confirmado. (A-008)
2. WHEN um rascunho é gerado THEN the system SHALL enviar ao modelo de IA todos os `profile.projects` do perfil, sem limitar a 2 projetos.
3. WHEN um currículo é importado THEN the system SHALL normalizar o texto com NFKC, convertendo ligaduras como `ﬁ` e `ﬀ` em caracteres simples.
4. WHEN a exportação gera MD, PDF ou DOCX THEN the system SHALL incluir nome, telefone, e-mail, LinkedIn e GitHub quando presentes no perfil. (RF-20)
5. WHEN a exportação gera MD, PDF ou DOCX THEN the system SHALL incluir projetos, formação, cursos e idiomas quando presentes no conteúdo aprovado.
6. The system SHALL NOT escrever `gaps`, `keywords` nem rótulos internos nos arquivos MD, PDF e DOCX, mantendo-os apenas na tela de revisão. (A-009)
7. WHEN o PDF é gerado THEN the system SHALL usar uma fonte TrueType com suporte Unicode, preservando caracteres fora de Latin-1 e o travessão entre cargo e empresa sem substituí-los por `?`. (A-005)
8. The system SHALL manter habilidades interpessoais (`soft_skills`) em campo separado das habilidades técnicas (`skills`). (A-008)
9. WHEN a validação conclui THEN os três formatos SHALL ser gerados do mesmo conteúdo aprovado e da mesma versão do rascunho. (RF-20, RNF-07)

**Independent Test**: Importar currículo com ligaduras, confirmar perfil com 3 projetos e gerar os três formatos; verificar nome/contato/projetos/formação/cursos/idiomas em todos, ausência de "Gaps"/"Keywords" e de "?", e habilidades interpessoais separadas.

---

### P0: DOCX no molde do anexo 1 ⭐ MVP

**User Story**: Como candidato, quero baixar um DOCX com o desenho do anexo 1 para candidaturas ATS e para abrir no Word.

**Why P0**: Entrega P0 do documento; o DOCX é monocoluna e legível por ATS (RF-27).

**Acceptance Criteria**:

1. WHEN o DOCX é exportado THEN the system SHALL reproduzir o desenho de `anexo-1-curriculo-canva`: cabeçalho com nome centralizado, em negrito e sublinhado, e contato logo abaixo; Objetivo com rótulo à esquerda, níveis em negrito ("ESTÁGIO | TRAINEE | JÚNIOR") e parágrafo centralizado; Formação com instituição e curso e período em itálico; Cursos em lista com traço (curso, instituição, carga horária); Projetos com nome, descrição e link do GitHub; Habilidades técnicas e idiomas em linhas separadas por `|`; Habilidades interpessoais em marcadores; Arial, uma coluna e títulos em negrito com dois-pontos. (A-001, A-006)
2. WHEN o DOCX é exportado THEN the system SHALL usar página A4, margens de 2 cm, texto de 11 pt e uma coluna, limitando o documento a no máximo 2 páginas. (AD-002)
3. WHEN perfis com 0, 3 e 6 projetos exportam DOCX THEN the system SHALL renderizar todos os projetos sem cortar texto e sem exceder 2 páginas. (A-002)
4. The system SHALL recomendar o DOCX para candidaturas por sistemas ATS na interface, por ser monocoluna. (A-012, RF-27)

**Independent Test**: Gerar DOCX para perfil de teste com 0, 3 e 6 projetos e conferir seções, fonte Arial, A4, ausência de corte e limite de 2 páginas.

---

### P0: PDF no molde do anexo 2 ⭐ MVP

**User Story**: Como candidato, quero baixar um PDF com o desenho do anexo 2 e ver esse mesmo PDF na prévia.

**Why P0**: Entrega P0 do documento; a prévia hoje mostra texto redesenhado como imagem.

**Acceptance Criteria**:

1. WHEN o PDF é exportado THEN the system SHALL reproduzir o desenho de `anexo-2-modelo-word`: fundo creme, linhas divisórias, três colunas e margens de 1,27 cm, com títulos em português, mapeando Nome e cargo da vaga, Contato (telefone, GitHub ou LinkedIn, e-mail), Perfil (resumo direcionado à vaga), Formação e cursos em "Formação", competências agrupadas em "Competências", Idiomas no lugar de "Hobbies" e Experiência em duas colunas. (A-001, A-003, AD-003, A-004)
2. IF o perfil não possui experiência profissional THEN o PDF SHALL exibir "Projetos" no lugar de "Experiência". (A-003, AD-003)
3. WHEN o PDF é exportado THEN the system SHALL usar fonte livre Libre Franklin e página A4, limitando o documento a no máximo 2 páginas e priorizando 1 página. (AD-002, AD-004)
4. WHEN perfis com 0, 3 e 6 projetos exportam PDF THEN the system SHALL renderizar todos os projetos sem cortar texto e sem exceder 2 páginas. (A-002)
5. WHEN a prévia de exportação é aberta THEN the system SHALL exibir o arquivo PDF real gerado, em vez de texto redesenhado como imagem. (A-012)

**Independent Test**: Gerar PDF para perfil de teste com e sem experiência e com 0, 3 e 6 projetos; conferir fundo creme, colunas, títulos em português, "Idiomas", "Projetos" quando sem experiência, A4 e prévia do PDF real.

---

### P0: Responsabilidades e requisitos reais da vaga ⭐ MVP

**User Story**: Como candidato, quero ver responsabilidades e requisitos extraídos da descrição real da vaga, sem texto inventado e sem refazer a análise a cada clique.

**Why P0**: Entrega P0 do documento; a análise atual fabrica dados e costuma ficar sem requisitos.

**Acceptance Criteria**:

1. IF não há chave Groq ou a chamada ao modelo falha THEN the system SHALL retornar `responsibilities: []` e informar "análise indisponível", sem emitir texto genérico como "Perform {cargo} responsibilities". (A-009)
2. WHEN uma vaga é analisada THEN the system SHALL extrair `requirements` da descrição e persistir esse campo na vaga.
3. WHEN a análise é solicitada sem provedor de IA THEN the system SHALL aplicar extrator por títulos ("Responsabilidades", "Requisitos", "Diferenciais") em anúncios estruturados e marcar como "não informado" o que não for encontrado. (A-010)
4. WHEN a extração usa o modelo de IA THEN the system SHALL pedir saída em português, apenas com itens presentes no texto e o trecho de origem de cada item.
5. The system SHALL NOT exibir nenhum item de responsabilidade ou requisito ausente da descrição original da vaga.
6. WHEN a busca SerpAPI retorna `job_highlights` THEN the system SHALL armazenar responsabilidades, qualificações e benefícios em campos separados, sem achatar blocos em texto corrido com `|` nem perder quebras de linha.
7. WHEN uma vaga vem do Jooble THEN the system SHALL marcá-la como "descrição parcial" e oferecer o link do anúncio.
8. WHEN o usuário abre uma vaga do Radar THEN the system SHALL buscar o detalhe completo sob demanda, sem limitar o detalhe às 10 primeiras vagas da lista. (A-011)
9. WHEN o resultado de uma análise é salvo THEN the system SHALL reaproveitá-lo em cliques e gerações posteriores da mesma vaga, recalculando apenas se a descrição mudar. (A-011)

**Independent Test**: Analisar vaga estruturada sem chave Groq (extrator por títulos), vaga com `job_highlights` do SerpAPI e trecho do Jooble; verificar nenhum item inventado, `requirements` persistido, marcação de "descrição parcial" e reaproveitamento do resultado salvo.

---

### P1: Origem, empresa e data de publicação ⭐ MVP

**User Story**: Como candidato, quero distinguir empresa contratante, plataforma e fonte, e ver uma data confiável em cada cartão de vaga que não se perca em novas buscas.

**Why P1**: Entrega P1 do documento; hoje plataforma e fonte se confundem e `posted_at` vazio apaga data já salva.

**Acceptance Criteria**:

1. The `Job` model SHALL distinguir `company` (empresa contratante), `publisher` (plataforma onde foi publicada) e `source` (fonte que coletou), além de `published_at` (data real), `date_precision` (`exact`, `approximate`, `updated`) e `apply_url`.
2. WHEN a vaga vem do SerpAPI THEN the system SHALL extrair a plataforma de `via` e `apply_options`, converter datas relativas ("há 3 dias") a partir da coleta e marcá-las como `approximate`.
3. WHEN a vaga vem do Jooble THEN the system SHALL extrair a plataforma de `source_site` e rotular `updated` como "atualizada em", com `date_precision` igual a `updated`.
4. WHEN a vaga vem do Radar THEN the system SHALL validar o formato de `published_at` e alternativas, separando data de publicação de data de captura.
5. WHEN a vaga vem do Tavily THEN the system SHALL usar o domínio do link como plataforma e exibir "não informada" quando não houver data.
6. IF a empresa não vier na vaga THEN the system SHALL exibir "empresa não informada" e SHALL NOT deduzi-la pelo domínio.
7. WHEN `job_repo.upsert` atualiza uma vaga THEN the system SHALL NOT apagar uma `published_at` já salva com valor vazio ou ausente.
8. WHEN a mesma vaga aparece em plataformas, links ou buscas diferentes THEN the system SHALL preservar todas as plataformas e todos os links associados.
9. WHEN o SerpAPI fornece `apply_options` THEN the system SHALL preferir o link do site da empresa em vez do primeiro link da lista.
10. The system SHALL NOT marcar toda vaga do Radar como ativa sem conferência de evidência de atividade. (RF-11)
11. WHEN um cartão de vaga é exibido THEN the system SHALL mostrar empresa, plataforma, data com precisão e fonte em uma frase, como "Acme · publicada no LinkedIn há cerca de 3 dias · encontrada via SerpAPI", ou "não informada" quando ausente.
12. WHEN uma nova busca reencontra uma vaga já persistida THEN the system SHALL manter a data de publicação até então salva.

**Independent Test**: Persistir vaga com data exata, reexecutar busca com `posted_at` vazio e com outra plataforma/link; verificar que a data sobrevive, plataformas e links são acumulados, empresa ausente vira "empresa não informada" e a frase do cartão mostra plataforma e data.

---

### P0: Migração do banco e estrutura compartilhada ⭐ MVP

**User Story**: Como mantenedor, quero que bancos locais existentes sejam migrados sem perda de dados e que os três exportadores consumam uma única estrutura de currículo.

**Why P0**: Entregas 3 e 4 alteram a tabela `jobs`; bancos locais precisam de migração e os moldes exigem código compartilhado.

**Acceptance Criteria**:

1. WHEN o banco local é inicializado THEN the system SHALL executar uma migração aditiva e idempotente que adicione as colunas de origem/data a `jobs` e os campos novos a `profiles`, preservando registros existentes. (A-007)
2. The system SHALL manter uma única estrutura de currículo em `services/exporters/templates/`, consumida pelos exportadores de MD, DOCX e PDF. (A-006)
3. The system SHALL-NOT versionar arquivos de modelo proprietários nem currículos pessoais no repositório.

**Independent Test**: Inicializar banco com dados de vaga/perfil pré-existentes, executar a migração duas vezes e confirmar presença das colunas novas, preservação dos registros e idempotência.

---

## Edge Cases

1. IF nenhum provedor de IA está configurado e a descrição não tem títulos reconhecíveis THEN a análise SHALL retornar "análise indisponível" e `não informado` para os campos ausentes. (A-009, A-010)
2. IF o perfil tem 0 projetos THEN os moldes SHALL omitir a seção "Projetos" sem deixar marcador vazio. (A-002, AD-003)
3. IF a descrição da vaga é alterada entre buscas THEN a análise salva SHALL ser recalculada. (A-011)
4. IF um caractere Unicode não existe na fonte TrueType THEN o exportador SHALL usar fonte com cobertura ampla em vez de substituir por `?`. (A-005)
5. IF um texto excede 2 páginas em A4 THEN o exportador SHALL ajustar espaçamento/quebras para caber sem cortar conteúdo. (A-002)
6. IF `published_at` de uma fonte está em formato inválido THEN o sistema SHALL exibir "não informada" e SHALL NOT sobrescrever uma data válida já salva. (A-009)

---

## Requirement Traceability

| Requirement ID | Story | Origem | Status |
| --- | --- | --- | --- |
| CONT-01 | P0 Conteúdo | `docs/melhorias-moldes-dados.md` "Corrigir antes" | Pending |
| CONT-02 | P0 Conteúdo | "A geração envia só 2 projetos" | Pending |
| CONT-03 | P0 Conteúdo | "A extração mantém ligaduras" | Pending |
| CONT-04 | P0 Conteúdo | `ResumeContent` sem nome/contato | Pending |
| CONT-05 | P0 Conteúdo | DOCX/PDF/MD omitem seções | Pending |
| CONT-06 | P0 Conteúdo | "imprimem Gaps/Keywords" | Pending |
| CONT-07 | P0 Conteúdo | "PDF troca caracteres por ?" | Pending |
| CONT-08 | P0 Conteúdo | "Habilidades interpessoais se misturam" | Pending |
| CONT-09 | P0 Conteúdo | RF-20, RNF-07 | Pending |
| TMPL-01 | P0 DOCX | Anexo 1, AD-001 | Pending |
| TMPL-02 | P0 DOCX | AD-002 | Pending |
| TMPL-03 | P0 DOCX | Entrega 2 | Pending |
| TMPL-04 | P0 DOCX | RF-27, A-012 | Pending |
| TMPL-05 | P0 PDF | Anexo 2, AD-001, AD-004 | Pending |
| TMPL-06 | P0 PDF | AD-003 | Pending |
| TMPL-07 | P0 PDF | AD-002, AD-004 | Pending |
| TMPL-08 | P0 PDF | Entrega 2 | Pending |
| TMPL-09 | P0 PDF | A-012 | Pending |
| JOBD-01 | P0 Análise | "Perform {cargo} responsibilities" | Implemented |
| JOBD-02 | P0 Análise | "`job.requirements` nunca é preenchido" | Implemented |
| JOBD-03 | P0 Análise | Extrator por títulos, A-010 | Implemented |
| JOBD-04 | P0 Análise | "O pedido ao modelo é genérico" | Implemented |
| JOBD-05 | P0 Análise | Entrega 3 | Implemented |
| JOBD-06 | P0 Análise | SerpAPI blocos | Implemented |
| JOBD-07 | P0 Análise | Jooble trecho | Implemented |
| JOBD-08 | P0 Análise | Radar 10 vagas, A-011 | Pending |
| JOBD-09 | P0 Análise | Análise refeita, A-011 | Implemented |
| ORIG-01 | P1 Origem | "Criar os campos", AD-001 | Pending |
| ORIG-02 | P1 Origem | SerpAPI | Pending |
| ORIG-03 | P1 Origem | Jooble | Pending |
| ORIG-04 | P1 Origem | Radar | Pending |
| ORIG-05 | P1 Origem | Tavily | Pending |
| ORIG-06 | P1 Origem | "empresa não informada" | Pending |
| ORIG-07 | P1 Origem | `job_repo.upsert` | Pending |
| ORIG-08 | P1 Origem | "Guardar todas as plataformas e links" | Pending |
| ORIG-09 | P1 Origem | "Preferir o link do site da empresa" | Pending |
| ORIG-10 | P1 Origem | RF-11 | Pending |
| ORIG-11 | P1 Origem | Cartão da vaga | Pending |
| ORIG-12 | P1 Origem | Entrega 4 | Pending |
| MIGR-01 | P0 Migração | "bancos locais precisam de migração" | Pending |
| MIGR-02 | P0 Migração | "estrutura única de currículo" | Pending |
| MIGR-03 | P0 Migração | "sem versionar o arquivo do modelo" | Pending |

**Coverage:** 38 total, 38 mapped to stories, 0 unmapped.

---

## Sources *(resumo)*

- `docs/melhorias-moldes-dados.md` — fonte principal, binding para escopo, prioridades e regras.
- Decisões do usuário nesta sessão: "primeiro molde = word/docx, segundo molde = pdf", "priorize deixar 1 pagina, mas ate 2 paginas sim", "Sim, com certeza", "coloquei eles em /docs/visual-refs", "matenha uma spec unica".
