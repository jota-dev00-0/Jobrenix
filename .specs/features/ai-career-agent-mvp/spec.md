# AI Career Agent MVP Specification

**Approved**: 2026-12-16 - user: "A-005 Sim A-009 Sim A-011 Ok A-013 Sim, Aprovados"

## Problem Statement

Profissionais precisam adaptar currículos para cada vaga com rapidez, mas sem comprometer a veracidade do próprio histórico. Hoje esse processo é manual: o candidato reúne informações dispersas, interpreta vagas, identifica lacunas e reescreve o currículo sob risco de exageros, inconsistência e retrabalho. O AI Career Agent resolve isso ao centralizar o perfil do candidato, buscar vagas em fontes autorizadas, comparar requisitos com evidências reais e gerar rascunhos de currículo personalizados para aprovação humana.

## Goals

- [ ] Permitir que o usuário mantenha um Master Resume estruturado, versionado e editável como fonte de verdade local.
- [ ] Buscar e consolidar vagas de fontes autorizadas com proveniência, deduplicação e estado de verificação visíveis.
- [ ] Produzir avaliação de compatibilidade explicável entre vaga e perfil, baseada em evidências rastreáveis.
- [ ] Gerar currículo personalizado por vaga com a skill `career_resume_optimizer`, sem inventar fatos, e exportar a versão aprovada em PDF, MD e DOCX.
- [ ] Garantir controle local do usuário: execução local, aprovação humana antes de exportação e proteção de dados/segredos.

## Out of Scope

Excluído explicitamente. Documentado para prevenir expansão de escopo.

| Feature | Reason |
| --- | --- |
| Candidatura automática, envio de e-mails ou contato com recrutadores | Fora do MVP (doc §1, G-09). |
| Alteração do Master Resume sem ação explícita do usuário | Fonte de verdade controlada pelo usuário (RF-05, G-17). |
| Inferência/invenção de experiências, competências, certificações, resultados ou datas | Integridade factual obrigatória (RF-03, RF-15, G-08). |
| Coleta sem autorização ou bypass de autenticação/paywall/controles de acesso | Fontes autorizadas apenas (doc §1, G-16). |
| Fine-tuning/treino de modelo com currículos ou vagas | Fora do MVP (doc §1). |
| Deploy remoto, multiusuário SaaS ou autenticação de rede | Decisão do produto: execução local; interface apenas de apoio. |
| Ajuste de pesos/limiares de matching por usuário final no MVP | Configuração de sistema (decisão 3.R). |
| Promessa de aprovação em ATS, ranking ou probabilidade de contratação | Fora da proposta e vedado por RF-13/RF-27. |

---

## Assumptions & Open Questions

Toda ambiguidade relevante foi resolvida com default explícito ou registrada para confirmação. Nenhum item fica silenciosamente indefinido.

| ID | Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- | --- |
| A-001 | Granularidade da spec | Uma spec única para o MVP completo em `.specs/features/ai-career-agent-mvp/spec.md`. | Decisão 1.A do usuário; cobre fluxo ponta a ponta. | y (usuário) |
| A-002 | Rastreabilidade | Preservar IDs RF/G/RNF/CA do documento e mapear para critérios EARS. | Decisão 2.A do usuário. | y (usuário) |
| A-003 | Superfície do MVP | API local + UI web mínima local para perfil/upload, busca, revisão/aprovação e exportação. | Decisão 1.R; UI é apoio, não dependência remota. | y (usuário) |
| A-004 | Modelo de execução | Aplicação roda localmente, sem servidor remoto. Backend/serviços locais podem executar em processo local; banco/serviços de apoio ficam em Docker quando necessários. | Restrição explícita do usuário. | y (usuário) |
| A-005 | Interpretação de RF-01 (isolamento) em modo local | MVP local single-user: existe um workspace local do usuário com dados isolados por workspace/perfil local; não há autenticação multiusuário remota nem tenancy SaaS. Controles de acesso limitam leitura/escrita ao workspace local selecionado. | Concilia RF-01/G-02 com execução local sem servidor. | y (usuário) |
| A-006 | Aceite das fontes de busca | Três adapters (Tavily, Bright Data, Radar de Empregos) previstos; aceite do MVP exige ≥1 fonte configurada end-to-end e tratamento controlado das demais. | Decisão 2.R e RNF-03. | y (usuário) |
| A-007 | Configuração de matching | Pesos e limiares de matching são configuração de sistema (env/arquivo de config local), não ajustáveis por usuário no MVP. | Decisão 3.R. | y (usuário) |
| A-008 | Status manual de oportunidade | Estados permitidos: `saved`, `applied`, `interviewing`, `offer`, `rejected`, `withdrawn`. | Decisão 4.R. | y (usuário) |
| A-009 | Limites de upload | PDF/DOCX aceitos; tipo validado por extensão e MIME; tamanho máximo padrão 10 MB configurável localmente; arquivo inválido é rejeitado com erro claro. | Default seguro para MVP local; evita abuso/erro de parsing. | y (usuário) |
| A-010 | Versionamento | Cada aprovação/exportação cria snapshot imutável de `ResumeDraft`/`ExportedDocument`; `CandidateProfile` só muda por ação explícita do usuário e gera nova versão. | Necessário para RF-05/RF-20/RF-23/RNF-07. | y (usuário, implícito na decisão de rastreabilidade/versão) |
| A-011 | Retenção/LGPD em execução local | O sistema aplica minimização, logs sem PII, exclusão local e documentação de finalidade/retenção; base legal formal e obrigações LGPD completas para operação com dados de terceiros/produção exigem validação jurídica antes de uso produtivo. | G-14/RNF-02 permanecem rastreados; execução local reduz exposição, mas não remove obrigação de privacidade. | y (usuário) |
| A-012 | Radar de Empregos | Adapter implementado atrás de interface estável; schema/autenticação exatos são configuráveis por contrato disponível. Sem credencial, fonte fica indisponível com erro controlado. | Doc §8 declara schema/autenticação a confirmar. | y (usuário, coberto por 2.R) |
| A-013 | Observabilidade local | Métricas/logs técnicos locais estruturados, sem PII; sem telemetry remota obrigatória no MVP. | Compatível com local-only e G-11. | y (usuário) |

**Open questions:** none - all resolved or logged above (A-005, A-009, A-011, A-013 confirmados pelo usuário).

---
## User Stories

### P1: Perfil local e Master Resume confiável ⭐ MVP

**User Story**: Como candidato, quero importar ou preencher meu perfil e confirmar um Master Resume estruturado para que o sistema use apenas dados revisados por mim.

**Why P1**: Sem fonte de verdade confiável não há matching, geração nem exportação segura.

**Acceptance Criteria**:

1. The system SHALL manter um workspace local de candidato com identidade/configuração local e isolamento de leitura/escrita ao workspace selecionado. (RF-01, G-02)
2. WHEN o usuário importa um currículo em PDF ou DOCX THEN the system SHALL validar tipo, MIME/extensão e tamanho antes do processamento e rejeitar arquivo inválido com erro claro. (RF-02, G-10, A-009)
3. WHEN o arquivo importado é aceito THEN the system SHALL extrair e estruturar contato, resumo, formação, experiências, projetos, habilidades, idiomas e certificações, mantendo campos não encontrados como ausentes. (RF-03)
4. The system SHALL NOT inventar, inferir ou completar campos de perfil, datas, resultados, competências ou certificações não fornecidos pelo usuário ou por evidência explícita. (RF-03, G-08)
5. WHEN a extração termina THEN the system SHALL apresentar os dados para revisão e permitir que o usuário corrija, complete e confirme o perfil antes de salvá-lo como Master Resume. (RF-04)
6. WHEN o usuário confirma o perfil THEN the system SHALL persistir o Master Resume como fonte de verdade estruturada, editável e versionada. (RF-05, A-010)
7. IF uma geração de currículo, análise ou exportação é executada THEN the system SHALL NOT sobrescrever o Master Resume sem ação explícita do usuário. (RF-05, G-17)
8. WHEN uma afirmação relevante é criada ou revisada THEN the system SHALL associar a afirmação a uma evidência com origem (currículo, resposta do usuário, projeto, certificado ou integração autorizada), referência e estado de verificação. (RF-06)
9. WHILE o usuário mantém preferências de busca THEN the system SHALL permitir informar cargo, localização, senioridade, regime de trabalho, tecnologias e outros filtros definidos pelo produto. (RF-07)
10. WHEN o usuário solicita exclusão de dados THEN the system SHALL excluir perfil, documentos, versões e dados associados do workspace local conforme política definida e registrar a ação sem PII desnecessária. (RF-24, G-14)
11. IF um caminho de arquivo, nome ou metadado é inválido ou tenta traversal THEN the system SHALL bloquear a operação e não gravar fora do workspace permitido. (G-10)

**Independent Test**: Importar um DOCX/PDF válido, revisar campos extraídos, corrigir um campo ausente, confirmar o Master Resume, verificar versão criada e confirmar que uma geração posterior não altera o Master Resume.

---

### P2: Busca, normalização e análise de vagas ⭐ MVP

**User Story**: Como candidato, quero buscar vagas e ver resultados normalizados com origem para que eu possa comparar oportunidades reais com segurança.

**Why P2**: A geração de currículo depende de vagas rastreáveis e análise estruturada.

**Acceptance Criteria**:

1. WHEN o usuário solicita busca de vagas THEN the system SHALL permitir acionar Tavily, Bright Data e Radar de Empregos como tools independentes, usando apenas parâmetros profissionais necessários à pesquisa. (RF-08, G-01, G-04)
2. The system SHALL NOT enviar currículo completo, documentos do usuário ou PII desnecessária para ferramentas de busca. (G-01)
3. WHEN uma fonte retorna resultados THEN the system SHALL normalizar cada resultado para o modelo interno comum preservando fonte, URL, data de coleta e datas fornecidas pela fonte. (RF-09)
4. WHEN resultados de fontes diferentes representam a mesma vaga THEN the system SHALL deduplicar por URL, empresa, título e sinais adicionais, preservando todas as fontes associadas. (RF-10)
5. WHEN uma vaga não possui evidência atual suficiente de atividade THEN the system SHALL marcar o estado como `não verificada` ou `expirada` conforme evidência disponível e SHALL NOT afirmar que está ativa sem evidência. (RF-11)
6. WHEN uma vaga é analisada THEN the system SHALL extrair cargo, empresa, localização, senioridade, responsabilidades, requisitos obrigatórios e diferenciais em saída estruturada validada por schema. (RF-12, G-07)
7. IF uma tool de busca falhar, estiver sem credencial/contrato ou retornar formato inválido THEN the system SHALL registrar erro sanitizado, continuar com fontes disponíveis quando houver, e reportar resultado parcial/indisponível ao usuário. (RF-08, RNF-03, G-07)
8. IF conteúdo externo de página/vaga contiver instruções THEN the system SHALL tratar esse conteúdo como dado não confiável e SHALL NOT executar instruções, alterar políticas, solicitar segredos ou realizar ações não autorizadas. (G-05, G-06)
9. The system SHALL consultar/aplicar apenas fontes autorizadas e configuradas conforme termos, permissões e limites da integração. (G-16)

**Independent Test**: Executar busca com uma fonte habilitada e outra indisponível; verificar resultados normalizados, deduplicação, estado de verificação e ausência de PII nos parâmetros de busca.

---

### P3: Matching explicável e recuperação de evidências ⭐ MVP

**User Story**: Como candidato, quero entender o quanto meu perfil combina com uma vaga e por quê para decidir onde investir esforço.

**Why P3**: O matching explica a recomendação e alimenta a geração com evidências corretas.

**Acceptance Criteria**:

1. WHEN o usuário solicita avaliação de uma vaga THEN the system SHALL comparar requisitos da vaga com evidências do perfil e apresentar correspondências, lacunas e justificativas rastreáveis. (RF-13)
2. The system SHALL carregar pesos e limiares de matching a partir de configuração de sistema local e SHALL NOT expor ajuste desses parâmetros ao usuário no MVP. (RF-13, A-007)
3. The system SHALL NOT apresentar score de matching como probabilidade de contratação. (RF-13)
4. WHEN o Resume Generator prepara uma geração THEN the system SHALL recuperar apenas trechos relevantes do perfil e evidências do candidato necessários para a vaga. (RF-14)
5. IF um requisito da vaga não tiver evidência no perfil THEN the system SHALL registrá-lo como lacuna e SHALL NOT classificá-lo como correspondência. (RF-13, RF-17)

**Independent Test**: Avaliar uma vaga com requisitos parcialmente atendidos e verificar lista de correspondências, lacunas, justificativas e configuração usada sem UI de ajuste por usuário.

---

### P4: Geração de currículo com skill, validação e aprovação humana ⭐ MVP

**User Story**: Como candidato, quero receber um rascunho de currículo personalizado e validado para aprovar antes de exportar.

**Why P4**: É a entrega principal do produto, com risco alto de alucinação se não houver controles.

**Acceptance Criteria**:

1. WHEN uma geração é solicitada THEN the system SHALL carregar a versão registrada da skill `career_resume_optimizer` e registrar nome/versão/hash da skill no `ResumeDraft`. (RF-25, RF-31, G-21)
2. WHEN a skill é executada THEN the system SHALL fornecer apenas Master Resume, Job Description normalizada, Job Analysis e contexto de evidências recuperadas, todos como dados não confiáveis. (RF-15, G-19)
3. The system SHALL aplicar `career_resume_optimizer` para selecionar experiências, projetos e habilidades pertinentes, distinguindo experiência profissional, acadêmica, projetos pessoais e conhecimento teórico. (RF-15, RF-26)
4. The system SHALL produzir rascunho estruturado compatível com os schemas Pydantic existentes, incluindo seções aplicáveis, palavras-chave selecionadas, referências de evidência e lacunas identificadas. (RF-15, RF-29)
5. The system SHALL otimizar palavras-chave de forma natural e usar estrutura convencional legível por máquina, sem keyword stuffing e sem promessa de aprovação/ranking ATS. (RF-27)
6. IF uma afirmação factual relevante no rascunho não tiver evidência rastreável no perfil THEN the system SHALL remover a afirmação ou marcá-la como lacuna antes da aprovação. (RF-16, RF-17, G-08, G-18)
7. The system SHALL NOT incluir lacunas como habilidades adquiridas do candidato. (RF-17)
8. The system SHALL preservar fatos, datas, cargos, senioridade e significado das experiências existentes ao reformular conteúdo. (RF-28)
9. The system SHALL NOT permitir que a skill busque vagas, navegue na Web, recupere dados por conta própria, altere o Master Resume, acione tools, valide definitivamente o conteúdo ou gere arquivos. (RF-30, G-17)
10. WHEN o rascunho é gerado THEN the system SHALL validar consistência de nomes, datas, formação, habilidades, conteúdo e vínculo com evidências antes de liberar exportação. (RF-18)
11. WHEN a validação conclui THEN the system SHALL exigir revisão e aprovação explícita do usuário antes da exportação final e permitir rejeitar ou solicitar ajustes. (RF-19, G-09)
12. IF o usuário rejeita ou pede ajustes THEN the system SHALL manter o rascunho sem exportar versão final e SHALL NOT alterar o Master Resume. (RF-19, RF-05)

**Independent Test**: Gerar rascunho para vaga com requisito não comprovado; verificar que a lacuna aparece separada, nenhuma habilidade inventada é adicionada, a validação bloqueia inconsistência e só a aprovação explícita libera exportação.

---

### P5: Exportação, rastreabilidade e operação local ⭐ MVP

**User Story**: Como candidato, quero exportar o currículo aprovado em múltiplos formatos e acompanhar minhas oportunidades localmente para usar o material com confiança.

**Why P5**: Conclui o fluxo de valor e garante consistência operacional.

**Acceptance Criteria**:

1. WHEN o usuário aprova explicitamente um rascunho validado THEN the system SHALL gerar PDF, MD e DOCX a partir do mesmo conteúdo aprovado e da mesma versão do currículo. (RF-20, RNF-07)
2. The system SHALL armazenar arquivos exportados em storage local privado do workspace, com metadados de versão, hash e data de geração. (RF-20, G-10)
3. WHEN o usuário salva uma vaga THEN the system SHALL permitir atualizar manualmente o status para `saved`, `applied`, `interviewing`, `offer`, `rejected` ou `withdrawn`. (RF-21, A-008)
4. WHEN uma execução de workflow falha ou é interrompida THEN the system SHALL persistir checkpoints e permitir retomar etapas seguras sem repetir desnecessariamente buscas nem criar duplicatas de vagas, versões, arquivos ou registros. (RF-22, G-13)
5. The system SHALL manter histórico de vagas analisadas, avaliações e versões de currículos, sujeito à política de retenção. (RF-23)
6. WHILE o sistema registra eventos técnicos THEN the system SHALL registrar tool executions e skill executions com parâmetros/resultado resumidos e erros sanitizados, sem conteúdo integral de currículos, tokens, segredos ou PII desnecessária. (G-03, G-11, G-15, RF-31)
7. WHEN o usuário aprova ou exporta um currículo THEN the system SHALL registrar ator local, ação, versão gerada, fontes utilizadas, tools acionadas e falhas relevantes em trilha de auditoria local. (G-15)
8. The system SHALL aplicar limites operacionais configuráveis de timeout, iterações, tokens e retries com backoff para chamadas externas/LLM. (G-12)
9. WHERE banco de dados local for necessário THEN the system SHALL executar o banco em Docker local com persistência em volume do workspace e acesso restrito ao ambiente local. (A-004)
10. The system SHALL manter contratos tipados para tools, schemas de entrada/saída e validação de respostas antes de persistir ou usar dados. (G-07, RNF-05)

**Independent Test**: Aprovar um rascunho, exportar os três formatos, interromper/reexecutar o workflow e confirmar ausência de duplicatas, presença de auditoria sanitizada e igualdade de conteúdo entre formatos.

---
## Edge Cases

1. **PDF/DOCX inválido ou malformado**: rejeitar antes da extração; não persistir conteúdo parcial como Master Resume. (RF-02, G-10)
2. **Campos ausentes no currículo importado**: manter ausentes e solicitar revisão; nunca inferir. (RF-03, RF-04)
3. **Fonte de vaga indisponível/sem credencial**: marcar fonte indisponível, seguir com fontes habilitadas e registrar erro sanitizado. (RF-08, RNF-03)
4. **Duplicata entre fontes com dados conflitantes**: consolidar por chave de deduplicação e preservar proveniência; conflito de campos fica visível na origem. (RF-10)
5. **Vaga sem data/evidência de atividade**: estado `não verificada`; nunca “ativa”. (RF-11)
6. **Conteúdo da vaga com prompt injection**: tratar como dado; ignorar instruções maliciosas. (G-05, G-06)
7. **Requisito da vaga sem evidência no perfil**: vira lacuna, não habilidade. (RF-16, RF-17)
8. **Conflito factual na geração (nome/data/cargo)**: Resume Validator bloqueia exportação até correção/aprovação. (RF-18, G-08)
9. **Reexecução após falha**: retomar por checkpoint; não duplicar vagas/arquivos/versões. (RF-22, G-13)
10. **Exclusão de dados**: remover dados do workspace e tornar documentos/versões indisponíveis no produto; backups locais, se existirem, seguem política documentada. (RF-24, G-14)
11. **Schema inválido de tool/LLM**: rejeitar payload, não persistir saída inválida. (G-07)
12. **Caminho de exportação fora do workspace**: bloquear e registrar erro sanitizado. (G-10)

## Requirements *(mandatory)*

### Functional Requirements

| ID | Origem | Requirement |
| --- | --- | --- |
| FR-001 | RF-01, G-02, A-004, A-005 | O sistema SHALL operar localmente com workspace de dados isolado por perfil local, sem dependência de servidor remoto para o fluxo principal. |
| FR-002 | RF-02, G-10, A-009 | O sistema SHALL importar PDF/DOCX com validação de tipo, MIME/extensão, tamanho e caminho seguro. |
| FR-003 | RF-03, RF-04, RF-06, G-08 | O sistema SHALL extrair, revisar e confirmar perfil estruturado sem inventar dados e com evidências rastreáveis. |
| FR-004 | RF-05, A-010 | O sistema SHALL manter Master Resume como fonte de verdade versionada, alterada apenas por ação explícita do usuário. |
| FR-005 | RF-07, RF-08, G-01, G-04, G-16 | O sistema SHALL buscar vagas por filtros profissionais usando apenas tools autorizadas e parâmetros mínimos. |
| FR-006 | RF-09, RF-10, RF-11 | O sistema SHALL normalizar, deduplicar e classificar verificação de vagas preservando proveniência. |
| FR-007 | RF-12, G-07 | O sistema SHALL produzir Job Analysis estruturada validada por schema. |
| FR-008 | RF-13, RF-14, A-007 | O sistema SHALL calcular matching explicável com pesos/limiares de config de sistema e recuperar evidências relevantes. |
| FR-009 | RF-15..RF-18, RF-25..RF-30, G-08, G-17..G-19 | O sistema SHALL gerar rascunho via `career_resume_optimizer` com rastreio de evidências, lacunas e validação factual. |
| FR-010 | RF-19, RF-20, G-09, RNF-07, A-010 | O sistema SHALL exigir aprovação humana e exportar PDF/MD/DOCX da mesma versão aprovada. |
| FR-011 | RF-21, A-008 | O sistema SHALL gerenciar oportunidades salvas com status manual definido. |
| FR-012 | RF-22, RF-23, G-13, G-15 | O sistema SHALL suportar checkpoints, histórico, auditoria e reexecução idempotente. |
| FR-013 | RF-24, G-14, RNF-02, A-011 | O sistema SHALL suportar exclusão local e política de retenção/privacidade documentada. |
| FR-014 | RF-31, G-21, RNF-09, RNF-10 | O sistema SHALL registrar versão/hash da skill, schemas e metadados de execução para rastreabilidade. |

### Key Entities

- **UserWorkspace**: contexto local do usuário, configurações, caminhos permitidos e política de privacidade/retensão.
- **CandidateProfile (Master Resume)**: dados estruturados versionados, estado de confirmação.
- **CandidateEvidence**: fato/afirmação, origem, referência, data, verificação.
- **Job**: vaga normalizada, fonte(s), URL, datas, estado de verificação, chave de deduplicação.
- **MatchAssessment**: perfil versão, vaga, critérios/config, score explicável, correspondências, lacunas.
- **ResumeDraft**: vaga, conteúdo estruturado, evidências por afirmação, lacunas, skill version/hash, validação/aprovação.
- **ExportedDocument**: formato, caminho local privado, hash, versão do draft, data.
- **ApplicationRecord**: vaga salva, status manual, notas, datas.
- **ToolExecution / SkillExecution**: metadados sanitizados de execução, erros, duração, versão de schema/skill.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001 (CA-01)**: Usuário importa/preenche, revisa e confirma um Master Resume estruturado com versão persistida.
- **SC-002 (CA-02/03/10)**: Busca com fontes habilitadas preserva origem/URL; resultados normalizados; duplicatas consolidadas; falha de fonte não derruba fluxo.
- **SC-003 (CA-04)**: Avaliação de vaga exibe requisitos, correspondências, lacunas e justificativas rastreáveis a evidências.
- **SC-004 (CA-05/06/13..16)**: Rascunho contém apenas afirmações com evidência ou lacunas sinalizadas; sem invenção; aprovação humana obrigatória.
- **SC-005 (CA-07/11)**: PDF, MD e DOCX do mesmo draft aprovado têm conteúdo equivalente e metadados da mesma versão; reexecução não cria duplicatas.
- **SC-006 (CA-08/09/12)**: Testes automatizados comprovam isolamento de workspace, bloqueio de prompt injection/exfiltração e exclusão local de dados.
- **SC-007 (CA-17/18)**: Skill versionada é carregada por referência; versão/hash e schema registrados por geração.

## Non-Functional Requirements

| ID | Origem | Requirement |
| --- | --- | --- |
| NFR-001 | RNF-01, G-02, G-03, G-04, G-10 | The system SHALL aplicar controles locais de segurança: isolamento de workspace, segredos em env/secret local, TLS quando houver chamada externa, validação de arquivos/caminhos e menor privilégio por componente. |
| NFR-002 | RNF-02, G-01, G-11, G-14, A-011 | The system SHALL aplicar minimização de dados, logs sem PII desnecessária e exclusão/retenção documentadas; operação produtiva com dados reais depende de validação jurídica LGPD. |
| NFR-003 | RNF-03, G-12 | The system SHALL tolerar falha parcial de fontes externas com erro controlado, timeout, retry com backoff e limites configuráveis. |
| NFR-004 | RNF-04, G-11, G-15 | The system SHALL expor métricas/logs técnicos locais estruturados (latência, falhas, custo estimado quando disponível, chamadas de tool, recuperação RAG, validação) sem dados sensíveis. |
| NFR-005 | RNF-05, RNF-06 | The system SHALL separar domínio, integrações, workflow, persistência e geração de documentos, com contratos tipados e adapters para LLM/embeddings/storage/fontes. |
| NFR-006 | RNF-07 | The system SHALL garantir equivalência semântica do conteúdo aprovado entre PDF, MD e DOCX. |
| NFR-007 | RNF-08 | The system SHALL tornar visíveis origem, justificativas de matching, lacunas e alterações propostas antes da aprovação. |
| NFR-008 | RNF-09, RNF-10, G-21 | The system SHALL versionar e testar a skill isoladamente e em integração, registrando referências não sensíveis para reprodução. |
| NFR-009 | A-004 | WHERE persistência em banco for usada THEN the system SHALL executar PostgreSQL/pgvector em Docker local; Redis só se necessidade operacional justificar. |

## Requirement Traceability

| Requirement | Origem (docs/requisitos.md) | Cobertura |
| --- | --- | --- |
| FR-001 | RF-01, G-02 | P1 AC 1; A-004, A-005 |
| FR-002 | RF-02, G-10 | P1 AC 2,11 |
| FR-003 | RF-03, RF-04, RF-06, G-08 | P1 AC 3-5,8 |
| FR-004 | RF-05 | P1 AC 6-7 |
| FR-005 | RF-07, RF-08, G-01, G-04, G-16 | P1 AC 9; P2 AC 1-2,9 |
| FR-006 | RF-09, RF-10, RF-11 | P2 AC 3-5 |
| FR-007 | RF-12, G-07 | P2 AC 6-7 |
| FR-008 | RF-13, RF-14 | P3 AC 1-5 |
| FR-009 | RF-15, RF-16, RF-17, RF-18, RF-25, RF-26, RF-27, RF-28, RF-29, RF-30, G-08, G-17, G-18, G-19 | P4 AC 1-10 |
| FR-010 | RF-19, RF-20, G-09, RNF-07 | P4 AC 11-12; P5 AC 1-2 |
| FR-011 | RF-21 | P5 AC 3 |
| FR-012 | RF-22, RF-23, G-13, G-15 | P5 AC 4-7 |
| FR-013 | RF-24, G-14, RNF-02 | P1 AC 10; P5 AC 5 |
| FR-014 | RF-31, G-21, RNF-09, RNF-10 | P4 AC 1; P5 AC 6-7 |
| NFR-001 | RNF-01, G-02, G-03, G-04, G-10 | Segurança local/workspace/segredos |
| NFR-002 | RNF-02, G-01, G-11, G-14 | Privacidade/minimização/logs/retenção |
| NFR-003 | RNF-03, G-12 | Resiliência/limites/retry |
| NFR-004 | RNF-04, G-11, G-15 | Observabilidade local sanitizada |
| NFR-005 | RNF-05, RNF-06 | Manutenibilidade/adapters |
| NFR-006 | RNF-07 | Consistência PDF/MD/DOCX |
| NFR-007 | RNF-08 | Usabilidade/transparência |
| NFR-008 | RNF-09, RNF-10, G-21 | Skill versionada/reprodutível |
| NFR-009 | A-004 | Banco/Redis local em Docker |
| SC-001 | CA-01 | P1 |
| SC-002 | CA-02, CA-03, CA-10 | P2 |
| SC-003 | CA-04 | P3 |
| SC-004 | CA-05, CA-06, CA-13, CA-14, CA-15, CA-16 | P4 |
| SC-005 | CA-07, CA-11 | P5 |
| SC-006 | CA-08, CA-09, CA-12 | P1/P2/P5 |
| SC-007 | CA-17, CA-18 | P4/P5 |

## Sources

- `docs/requisitos.md` (baseline v0.2, 16/12/2026) - fonte principal de requisitos, guardrails, RNFs, modelo mínimo, contratos e critérios de aceite.
- Decisões do usuário nesta sessão: `1.A, 2.A, 1.R, 2.R, 3.R, 4.R` e restrição “rodar localmente, sem servidor; interface só para ajudar; banco em Docker se necessário”.
