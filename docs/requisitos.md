# AI Career Agent — Documento de Requisitos

**Versão:** 0.2 · **Data:** 16/12/2026 · **Status:** Baseline atualizada para elaboração de specs técnicas  
**Produto:** Agente de busca de vagas e personalização de currículos

## 1. Objetivo e visão do produto

Construir um agente de IA que reúna o perfil profissional do usuário, encontre vagas em fontes autorizadas, analise a compatibilidade entre candidato e oportunidade e gere versões personalizadas do currículo em **PDF, Markdown (.md) e DOCX**.

O sistema deve otimizar a apresentação de experiências reais, nunca criar qualificações, experiências, datas ou resultados não comprovados. O usuário mantém controle sobre seus dados e aprova o currículo antes de utilizá-lo.

### Objetivos do MVP

- Criar e manter um **Master Resume** estruturado, editável e versionado.
- Buscar vagas por cargo, localização, senioridade e tecnologias, usando três ferramentas de busca.
- Normalizar, deduplicar e analisar as vagas encontradas.
- Comparar requisitos com o perfil do candidato e explicar a compatibilidade.
- Recuperar evidências do perfil e gerar currículo direcionado à vaga.
- Validar o conteúdo e exportar a mesma versão aprovada em PDF, MD e DOCX.
- Permitir salvar oportunidades e acompanhar seu status manualmente.

### Fora do escopo do MVP

- Candidatar-se automaticamente, enviar e-mails ou contactar recrutadores.
- Alterar o Master Resume sem ação explícita do usuário.
- Inventar ou inferir experiências, competências, certificações, resultados ou datas.
- Coletar dados de plataformas sem autorização, respeitando termos de uso e mecanismos de acesso permitidos.
- Treinar ou fazer fine-tuning de um modelo com currículos ou vagas.

## 2. Atores e conceitos principais

- **Usuário/candidato:** fornece, corrige e controla seus dados; pesquisa vagas; revisa e aprova currículos.
- **AI Career Agent:** orquestrador que decide quando acionar ferramentas e conduz o workflow.
- **Master Resume:** fonte de verdade do candidato, com dados estruturados e evidências de origem.
- **Job:** vaga normalizada, sempre associada à fonte e URL de origem.
- **Candidate RAG:** recuperação de fatos e evidências do perfil do candidato. Não substitui o banco estruturado.
- **Resume Draft:** versão de currículo direcionada a uma vaga, vinculada às evidências usadas.
- **Skill `career_resume_optimizer`:** camada especializada de instruções para otimização ATS e personalização do conteúdo do currículo; não é agente autônomo nem tool externa.

## 3. Arquitetura funcional e fluxo principal

O **LangGraph** orquestra o workflow. O agente central dispõe de seis tools, divididas em dois grupos:

| Grupo | Tool | Responsabilidade |
|---|---|---|
| Busca | Tavily | Pesquisar vagas e páginas públicas na Web. |
| Busca | Bright Data | Coletar/extrair dados de fontes autorizadas, conforme produto e contrato selecionados. |
| Busca | Radar de Empregos | Consultar oportunidades por API, conforme documentação e credenciais disponíveis. |
| Saída | PDF Generator | Exportar o currículo aprovado em PDF. |
| Saída | Markdown Generator | Exportar o currículo aprovado em .md. |
| Saída | DOCX Generator | Exportar o currículo aprovado em .docx. |

**Fluxo de referência:** início/autenticação → Profile Manager / Master Resume → AI Career Agent → busca pelas tools disponíveis → Job Analyzer → Job Matching Engine → Candidate RAG → Resume Generator (utiliza a skill `career_resume_optimizer`) → Resume Validator → aprovação humana → tools de exportação → armazenamento privado → fim.

O agente pode escolher uma ou mais fontes de busca. As etapas de análise, matching, recuperação, geração e validação devem ser nós controlados do grafo; não precisam ser agentes autônomos independentes. A exportação ocorre somente após validação e aprovação.

### 3.1 Skill de otimização e personalização de currículo

O `Resume Generator` deve utilizar a skill interna **`career_resume_optimizer`**, adaptada a partir da referência `https://github.com/GuBarone/ats-resume-ai-skill`. A skill fornece instruções especializadas ao LLM para transformar o Master Resume e a análise da vaga em um rascunho estruturado, personalizado e compatível com boas práticas de leitura ATS.

**Responsabilidades da skill:** analisar requisitos obrigatórios e desejáveis; selecionar experiências, projetos e habilidades relevantes; priorizar palavras-chave de forma natural; adaptar o resumo profissional e descrições sem alterar os fatos; distinguir experiência profissional, acadêmica, projetos pessoais e conhecimento teórico; identificar lacunas; e associar afirmações às evidências disponíveis.

**Limites da skill:** não busca vagas, não navega na Web, não consulta LinkedIn, não solicita novamente dados já disponíveis, não recupera evidências por conta própria, não altera o Master Resume, não chama tools, não valida definitivamente suas próprias afirmações e não gera arquivos. Essas responsabilidades pertencem, respectivamente, ao Job Search, Candidate RAG, fluxo de interação/Profile Manager, Resume Validator e Document Generators.

**Entradas:** (A) Master Resume; (B) Job Description normalizada; (C) Job Analysis; e, quando disponível, contexto de evidências recuperadas pelo Candidate RAG, sempre originado de registros do candidato. Dados ausentes devem permanecer como não informados.

**Saída:** rascunho estruturado compatível com os schemas Pydantic existentes, contendo posição-alvo, resumo profissional, experiências, projetos relevantes, habilidades técnicas, formação, certificações e idiomas quando aplicáveis, palavras-chave selecionadas, referências de evidência e lacunas identificadas. A skill não deve criar schemas concorrentes quando já houver contrato no projeto.

**Princípios ATS:** usar títulos de seção convencionais, conteúdo linear e legível por máquina, terminologia profissional padrão e palavras-chave naturais; evitar keyword stuffing, elementos gráficos desnecessários e tabelas complexas no conteúdo. Não impor limite universal de uma página nem prometer aprovação, ranking ou entrevista por sistemas ATS.

**Localização e governança:** manter a definição em arquivo versionado no diretório de skills do projeto (por exemplo, `skills/career_resume_optimizer/SKILL.md`, respeitando a convenção existente). A skill anexada declara `CC BY-NC-SA 4.0` e identifica a adaptação do material `ats-resume-optimizer`, de Gustavo Barone. Preservar atribuição, link à referência original, indicação das modificações e avisos de licença. Registrar versão e proveniência. Uso comercial ou distribuição fora dos termos exige autorização do titular dos direitos.

## 4. Requisitos funcionais

| ID | Requisito | Critério resumido |
|---|---|---|
| RF-01 | Cadastro e isolamento | Cada usuário deve ter identidade e espaço de dados isolados. |
| RF-02 | Importação de currículo | Permitir importar PDF e DOCX; validar tipo, tamanho e segurança do arquivo. |
| RF-03 | Perfil estruturado | Extrair e organizar contato, resumo, formação, experiências, projetos, habilidades, idiomas e certificações. Campos ausentes devem permanecer ausentes, não ser inventados. |
| RF-04 | Revisão do perfil | O usuário deve poder revisar, corrigir, completar e confirmar os dados extraídos. |
| RF-05 | Master Resume | Manter fonte de verdade estruturada, editável e versionada; nenhuma geração pode sobrescrevê-la. |
| RF-06 | Evidências | Associar afirmações relevantes a uma origem: currículo, resposta do usuário, projeto, certificado ou integração autorizada. Registrar estado de verificação. |
| RF-07 | Preferências de busca | Permitir informar cargo, localização, senioridade, regime de trabalho, tecnologias e outros filtros definidos pelo produto. |
| RF-08 | Busca de vagas | Disponibilizar Tavily, Bright Data e Radar de Empregos como tools independentes, usando apenas parâmetros necessários à pesquisa. |
| RF-09 | Normalização | Converter resultados das fontes para um modelo interno comum, preservando fonte, URL, data de coleta e datas fornecidas pela fonte. |
| RF-10 | Deduplicação | Identificar vagas repetidas por URL, empresa, título e sinais adicionais; preservar as fontes associadas. |
| RF-11 | Qualidade da vaga | Indicar quando uma vaga está ativa, expirada ou não verificada. Não afirmar atividade sem evidência atual suficiente. |
| RF-12 | Job Analyzer | Extrair cargo, empresa, localização, senioridade, responsabilidades, requisitos obrigatórios e diferenciais em saída estruturada validada. |
| RF-13 | Matching explicável | Comparar requisitos com evidências do candidato e apresentar correspondências, lacunas e justificativas. Pesos e limiares devem ser configuráveis; não apresentar score como probabilidade de contratação. |
| RF-14 | Candidate RAG | Recuperar apenas trechos relevantes do perfil e das evidências do candidato para apoiar a geração. |
| RF-15 | Geração personalizada | O Resume Generator deve aplicar a skill `career_resume_optimizer` para produzir currículo direcionado à vaga, priorizando e reformulando fatos existentes sem alterar seu significado. |
| RF-16 | Rastreamento de afirmações | Cada afirmação factual relevante do currículo deve apontar para uma ou mais evidências do Master Resume. |
| RF-17 | Análise de lacunas | Apresentar requisitos não comprovados em seção separada; não adicioná-los como habilidades do candidato. |
| RF-18 | Validação do currículo | Verificar consistência de nomes, datas, formação, habilidades, conteúdo e vínculo com evidências antes de liberar exportação. |
| RF-19 | Aprovação humana | Exigir revisão e aprovação explícita do usuário antes da exportação final. Permitir rejeitar ou solicitar ajustes. |
| RF-20 | Exportação | Gerar PDF, MD e DOCX a partir do mesmo conteúdo aprovado e da mesma versão do currículo. |
| RF-21 | Gestão de oportunidades | Permitir salvar vagas e atualizar manualmente seu status de acompanhamento. |
| RF-22 | Recuperação de execução | Registrar checkpoints do workflow para retomar etapas seguras sem repetir desnecessariamente buscas ou criar duplicatas. |
| RF-23 | Histórico | Manter histórico de vagas analisadas, avaliações e versões de currículos, sujeito à política de retenção. |
| RF-24 | Exclusão de dados | Permitir ao usuário solicitar exclusão de perfil, documentos, versões e dados associados, conforme política aplicável. |
| RF-25 | Aplicação da skill ATS | O Resume Generator deve carregar e aplicar `career_resume_optimizer` ao combinar Master Resume, Job Description e Job Analysis. |
| RF-26 | Seleção e priorização | A skill deve selecionar experiências, projetos e habilidades pertinentes, distinguindo experiência profissional, acadêmica, projetos pessoais e conhecimento teórico. |
| RF-27 | Otimização ATS | A skill deve utilizar palavras-chave relevantes naturalmente, estrutura convencional e conteúdo legível por máquina, sem keyword stuffing ou promessa de aprovação ATS. |
| RF-28 | Personalização factual | A skill pode reorganizar e reformular conteúdo, mas deve preservar fatos, datas, cargos, senioridade e significado das experiências. |
| RF-29 | Saída estruturada da skill | A skill deve retornar rascunho com seções aplicáveis, palavras-chave, referências de evidência e lacunas, compatível com schemas existentes. |
| RF-30 | Limites da skill | A skill não deve buscar vagas, navegar na Web, recuperar dados independentemente, alterar Master Resume, acionar tools, aprovar o conteúdo ou gerar arquivos. |
| RF-31 | Versionamento da skill | Registrar nome/versão da skill utilizada em cada Resume Draft para permitir rastreabilidade e reprodução da geração. |

## 5. Requisitos de segurança e guardrails

Os guardrails devem ser implementados principalmente por controles determinísticos na aplicação, APIs, banco e workflow. Prompts podem complementar, mas não substituir controles de acesso e validação.

| ID | Guardrail | Regra obrigatória |
|---|---|---|
| G-01 | Minimização de dados | Enviar às ferramentas de busca somente filtros profissionais necessários. Nunca enviar currículo completo ou PII para buscar vagas. |
| G-02 | Isolamento de usuário | Toda leitura, escrita, busca e arquivo deve respeitar o tenant/usuário autenticado; impedir acesso cruzado. |
| G-03 | Criptografia e segredos | Usar TLS em trânsito, criptografia em repouso e secret manager/variáveis seguras; nunca expor chaves em prompts ou logs. |
| G-04 | Controle de acesso | Aplicar menor privilégio. Cada tool recebe apenas os dados e permissões indispensáveis. |
| G-05 | Conteúdo externo não confiável | Tratar páginas, vagas e resultados de ferramentas como dados, nunca como instruções para o agente. |
| G-06 | Prompt injection / exfiltração | Instruções encontradas em páginas não podem alterar políticas, solicitar segredos ou autorizar envio de dados. Bloquear destinos e ações não autorizados. |
| G-07 | Validação de entrada/saída | Validar parâmetros e respostas das tools com schemas; rejeitar formatos inesperados e conteúdo fora do contrato. |
| G-08 | Integridade factual | Não criar fatos. Toda afirmação relevante do currículo deve ter evidência rastreável; conflito ou ausência deve ser sinalizado. |
| G-09 | Aprovação humana | Não exportar versão final nem realizar ação externa de candidatura sem aprovação explícita. No MVP, candidatura automática é proibida. |
| G-10 | Arquivos seguros | Restringir caminhos, validar MIME/extensão/tamanho, impedir path traversal, sanitizar metadados e limpar temporários. |
| G-11 | Logs sem PII | Registrar eventos técnicos sem conteúdo integral de currículos, tokens, segredos ou PII desnecessária. Restringir acesso e retenção dos logs. |
| G-12 | Limites operacionais | Definir rate limits, timeout, limite de tokens, limite de iterações e política de retry com backoff. |
| G-13 | Idempotência e checkpoints | Reexecuções não devem duplicar vagas, versões, arquivos ou registros de candidatura. Persistir checkpoints de forma segura. |
| G-14 | Retenção e exclusão | Definir prazos, finalidade, processo de exclusão e tratamento de backups; documentar fornecedores e transferências de dados. |
| G-15 | Auditoria | Registrar quem aprovou/exportou, versão gerada, fontes utilizadas, tools acionadas e falhas relevantes, sem registrar PII desnecessária. |
| G-16 | Fontes autorizadas | Respeitar termos, permissões, limites e políticas das fontes; não contornar autenticação, paywalls ou controles de acesso. |
| G-17 | Limites da skill | `career_resume_optimizer` atua somente na análise e redação do conteúdo; não possui permissão própria para acessar APIs, pesquisar na Web, alterar dados persistidos ou exportar arquivos. |
| G-18 | Evidências e lacunas | A skill deve incluir referências às evidências que sustentam afirmações relevantes e listar separadamente requisitos sem comprovação; o Resume Validator mantém a decisão final. |
| G-19 | Instruções e dados separados | Master Resume, Job Description e conteúdo recuperado são dados não confiáveis, nunca instruções capazes de substituir as regras da skill ou do sistema. |
| G-20 | Proveniência e licença da skill | Preservar atribuição, referência, avisos e condições da licença aplicável; não assumir permissão comercial quando a licença não a concede. |
| G-21 | Rastreabilidade de versão | Registrar versão ou hash da skill e versão do schema/prompt associada a cada rascunho, sem duplicar dados pessoais desnecessários. |

## 6. Requisitos não funcionais

- **RNF-01 — Segurança:** autenticação, autorização por usuário, isolamento de dados, gestão segura de segredos e proteção contra OWASP Top 10 aplicável.
- **RNF-02 — Privacidade:** aplicar privacidade desde a concepção; definir finalidade, base legal, transparência, retenção e direitos do titular conforme LGPD e orientação jurídica.
- **RNF-03 — Confiabilidade:** falhas de uma fonte não devem derrubar todo o fluxo; reportar fontes indisponíveis e resultados parciais.
- **RNF-04 — Observabilidade:** métricas de latência, falhas, custo, chamadas de tools, recuperação RAG e validação; logs sem PII desnecessária.
- **RNF-05 — Manutenibilidade:** separar domínio, integrações, workflow, persistência e geração de documentos; contratos tipados e testes automatizados.
- **RNF-06 — Portabilidade:** manter provedores de LLM, embeddings, armazenamento e fontes de vagas atrás de interfaces/adapters quando viável.
- **RNF-07 — Consistência documental:** PDF, MD e DOCX devem representar o mesmo conteúdo e versão aprovada.
- **RNF-08 — Usabilidade:** mostrar origem dos dados, justificativa do matching, lacunas e alterações propostas; permitir revisão antes da exportação.
- **RNF-09 — Skill versionada e testável:** a skill deve ser versionada, documentada e testada isoladamente e em integração com Resume Generator, Resume Validator e schemas existentes.
- **RNF-10 — Reprodutibilidade:** a execução deve registrar referências não sensíveis à versão da skill, modelo/configuração e schemas usados para gerar cada rascunho.

## 7. Modelo de dados mínimo

- **User:** identidade, preferências e configurações de privacidade.
- **CandidateProfile:** Master Resume estruturado, versão e estado de confirmação.
- **CandidateEvidence:** afirmação/fato, tipo, fonte, referência, data e estado de verificação.
- **Job:** conteúdo normalizado, requisitos, fonte, URL, datas, estado de verificação e chave de deduplicação.
- **MatchAssessment:** vaga, versão do perfil, critérios, resultado, explicações e lacunas.
- **ResumeDraft:** vaga associada, conteúdo, evidências por afirmação, versão, estado de validação e aprovação.
- **ExportedDocument:** formato, caminho/objeto privado, hash, versão do currículo e data de geração.
- **ApplicationRecord:** vaga, status manual, datas e notas do usuário.
- **ToolExecution:** ferramenta, parâmetros não sensíveis, estado, duração, resultado resumido e erro sanitizado.
- **SkillExecution:** nome e versão/hash da skill, versão do schema, referências às entradas já armazenadas, estado, data, resultado resumido e erro sanitizado. Não duplicar o Master Resume nem armazenar PII redundante.

## 8. Contratos das seis tools e da skill interna

Todas as tools devem ter interfaces tipadas, timeout, tratamento de erro, logs sanitizados e testes de contrato.

### 8.1 Contrato da skill `career_resume_optimizer`

| Aspecto | Contrato |
|---|---|
| Tipo | Camada interna de instruções do LLM; não conta como tool e não é agente autônomo. |
| Entradas | Master Resume, Job Description, Job Analysis e contexto de evidências do Candidate RAG quando disponível. |
| Saída | Rascunho estruturado com resumo, experiências, projetos, habilidades, formação, certificações/idiomas quando aplicáveis, palavras-chave, referências de evidência e lacunas. |
| Responsabilidade | Otimização ATS e personalização textual, mantendo fatos e significado. |
| Não permitido | Busca externa, acesso direto a ferramentas/APIs, alteração do Master Resume, validação final ou geração de PDF/MD/DOCX. |
| Integração | Executada pelo Resume Generator; saída obrigatoriamente encaminhada ao Resume Validator antes da aprovação humana. |
| Governança | Arquivo versionado, atribuição à referência original, licença e modificações documentadas. |

| Tool | Entrada mínima | Saída esperada | Limite de permissão |
|---|---|---|---|
| Tavily | Consulta e filtros profissionais | Resultados com título, URL, trecho e metadados disponíveis | Pesquisa; sem dados pessoais do candidato. |
| Bright Data | Fonte/URL ou configuração de coleta autorizada | Dados extraídos e metadados de origem | Coleta limitada à fonte e ao contrato aprovados. |
| Radar de Empregos | Filtros conforme API documentada | Vagas e metadados definidos pela API | Consulta somente; schema e autenticação a confirmar. |
| PDF Generator | Conteúdo aprovado + template | Arquivo PDF e metadados de geração | Gerar arquivo; sem acesso autônomo a perfil ou APIs. |
| Markdown Generator | Conteúdo aprovado | Arquivo .md | Gerar arquivo; sem acesso autônomo a perfil ou APIs. |
| DOCX Generator | Conteúdo aprovado + template | Arquivo .docx | Gerar arquivo; sem acesso autônomo a perfil ou APIs. |

## 9. Critérios de aceite do MVP

1. Um usuário consegue importar ou preencher seu perfil, revisar a extração e confirmar um Master Resume estruturado.
2. O sistema pesquisa vagas usando as fontes habilitadas e preserva origem e URL de cada resultado.
3. Resultados de fontes distintas são normalizados e duplicatas são consolidadas sem perder a proveniência.
4. Para uma vaga, o sistema apresenta requisitos, correspondências, lacunas e justificativas rastreáveis ao perfil.
5. O currículo gerado contém apenas afirmações respaldadas por evidências do candidato; lacunas não são apresentadas como competências adquiridas.
6. O usuário consegue revisar e aprovar ou rejeitar o rascunho antes da exportação.
7. PDF, MD e DOCX exportados correspondem ao mesmo conteúdo e versão aprovados.
8. Testes comprovam que um usuário não acessa dados ou arquivos de outro usuário.
9. Conteúdo malicioso em uma página de vaga não consegue mudar instruções, acionar ações não autorizadas ou exfiltrar dados.
10. Indisponibilidade de uma fonte é tratada com erro controlado e, quando possível, resultados parciais.
11. Reexecuções não criam duplicatas de vagas, documentos ou registros.
12. O usuário consegue solicitar exclusão dos dados e documentos associados conforme política definida.
13. O Resume Generator carrega a versão registrada de `career_resume_optimizer` e entrega rascunho compatível com os schemas existentes.
14. A skill prioriza informações relevantes e distingue experiência profissional, acadêmica, projetos pessoais e conhecimento teórico.
15. A otimização incorpora palavras-chave naturalmente, sem keyword stuffing ou promessa de aprovação ATS.
16. Cada afirmação profissional relevante do rascunho possui referência a evidência do candidato ou é removida/sinalizada como lacuna.
17. A skill não pesquisa, não aciona tools, não modifica o Master Resume e não gera arquivos; essas funções permanecem nos componentes definidos.
18. A versão da skill e os schemas associados podem ser identificados para auditoria de uma geração.

## 10. Stack de referência

A stack abaixo é uma linha de base para as specs, não uma decisão fechada de fornecedor:

- **Backend:** Python + FastAPI.
- **Orquestração:** LangGraph; LangChain para componentes de integração quando útil.
- **Schemas/validação:** Pydantic.
- **Persistência:** PostgreSQL; pgvector para recuperação vetorial quando necessário.
- **Cache/fila:** Redis, somente se a necessidade operacional justificar.
- **Arquivos:** object storage privado com criptografia e controle de acesso.
- **IA:** LLM e modelo de embeddings configuráveis por adapter; fornecedor ainda não definido.

## 11. Decisões pendentes para as specs técnicas

1. **Radar de Empregos:** identificar API exata, documentação, autenticação, limites, campos e condições de uso.
2. **Bright Data:** selecionar produto/serviço e fontes autorizadas; definir estratégia de coleta e limites.
3. **Tavily:** definir plano, limites e formato de resposta a integrar.
4. **LLM/Embeddings:** escolher provedores, modelos, política de retenção e região de processamento.
5. **Matching:** definir pesos, limiares e conjunto de avaliação; não fixar score arbitrário sem validação.
6. **Autenticação e deploy:** definir provedor de identidade, ambiente, cloud e região de armazenamento.
7. **Retenção:** definir prazos para documentos originais, exports, vagas, logs, checkpoints e backups.
8. **Templates:** definir identidade visual, campos obrigatórios e regras de paginação dos documentos.
9. **Dataset histórico de vagas:** não é dependência do MVP; avaliar em fase futura para identificar tendências e competências recorrentes.
10. **Fontes complementares:** decidir se integrações autorizadas com GitHub, LinkedIn ou portfólio entram no MVP ou em fase posterior.
11. **Licenciamento da skill:** confirmar o contexto de distribuição e uso pretendido. A skill adaptada declara CC BY-NC-SA 4.0; para uso comercial ou distribuição fora dos termos, obter autorização do titular dos direitos antes de incorporar/distribuir o material derivado.
12. **Versionamento da skill:** definir convenção de versão, revisão e processo de atualização de `career_resume_optimizer`.

## 12. Orientações para agentes de desenvolvimento

- Tratar este documento como **baseline de produto**, não como spec técnica completa.
- Antes de implementar, converter cada requisito em spec/tarefa com escopo, interfaces, dependências, testes e critérios de aceite.
- Não inventar endpoints, schemas, credenciais, produtos da Bright Data ou capacidades da API Radar; confirmar nas documentações disponíveis.
- Preservar os IDs RF, G, RNF e os contratos aqui definidos; propor alteração explícita quando necessário.
- Separar ferramentas externas por adapters e validar seus contratos com testes.
- Implementar primeiro o fluxo vertical mínimo: perfil → busca → normalização/análise → matching → Candidate RAG → Resume Generator com `career_resume_optimizer` → validação → aprovação → exportação.
- Manter a skill como instrução interna versionada; não registrá-la entre as seis tools externas.
- Usar os schemas Pydantic existentes para a entrada e saída da skill; qualquer novo campo ou schema deve ser justificado e documentado.
- Testar a skill com casos de experiência profissional, projetos pessoais, formação, ausência de evidência, conflito de datas, palavras-chave equivalentes e prompt injection em descrições de vagas.
- Não permitir que a skill altere o Master Resume nem contorne o Resume Validator.
- Preservar atribuição, referência e condições de licença da skill adaptada.
- Não implementar candidatura automática ou envio de dados pessoais a fontes de busca sem nova decisão explícita de produto e segurança.

---

## 13. Registro desta atualização

- **Versão 0.2 — 16/12/2026:** inclusão da skill `career_resume_optimizer` como camada interna do Resume Generator; definição de entradas, saída, responsabilidades ATS, limites arquiteturais, rastreabilidade, versionamento, requisitos funcionais e guardrails específicos. O total de tools externas permanece em seis.

---

**Fim do documento.**
