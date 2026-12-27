# STATE.md — Memória do projeto

Decisões de projeto (AD-NNN) e snapshot de handoff.

## Decisions log

| ID | Status | Decisão | Rationale |
| --- | --- | --- | --- |
| AD-001 | active | Cruzamento mantido: DOCX segue o anexo 1 (`Curriculo112026Sanitizado.pdf`, Canva) e PDF segue o anexo 2 (`TFe809680f...docx`, Word). | Confirmado pelo usuário: "primeiro molde = word/docx, segundo molde = pdf"; alinhado a `docs/melhorias-moldes-dados.md`. |
| AD-002 | active | A4 nos dois formatos, com até 2 páginas, priorizando 1 página. | Confirmado pelo usuário: "priorize deixar 1 pagina, mas ate 2 paginas sim"; substitui A3 (anexo 1) e Carta (anexo 2). |
| AD-003 | active | No PDF: idiomas no lugar de "Hobbies" e projetos no lugar de "Experiência" quando não houver experiência profissional. | Confirmado pelo usuário: "Sim, com certeza". |
| AD-004 | active | Fonte livre Libre Franklin no PDF, no lugar de Franklin Gothic Book (proprietária declarada no anexo 2). | Prescrito em `docs/melhorias-moldes-dados.md`; conferir o visual no Word. |
| AD-005 | active | Guardar vagas avulsas no histórico separado da busca. | Usuário: "Guardar fora da lista de busca (recomendado)". |
| AD-006 | active | Pedir texto para Gupy e Indeed até haver permissão clara. | Usuário: "Pedir texto até haver permissão clara (recomendado)". |
| AD-007 | superseded by AD-010 | Avaliar leitura com dez links fornecidos pelo usuário. | Usuário: "Usar 10 links que vou fornecer". |
| AD-008 | active | Usar vagas ordenadas pelo usuário como referência de matching. | Usuário: "Vou fornecer vagas ordenadas para referência". |
| AD-009 | active | Serviço de vagas independente com contrato HTTP e persistência própria. | Usuário: "Crie service indenpendente, melhor um aumento de complexidade a um aumento de acoplamento que pode ser evitado". |

| AD-010 | superseded by AD-011 | Amostra de cinco links fornecidos pelo usuário. | Usuário: "Reduza isso para apenas 5 links, seja mais economico o possivel". Substitui AD-007. |

| AD-011 | active | Cancelar amostra e leitura externa de links nesta entrega. | Usuário: "Nao precisa, esquece essa etapa". Resolver URL indexada e oferecer descrição manual. |

## Handoff snapshot

- Special Package: specs aprovadas em 2026-12-26 com "specs aprovadas"; design do serviço independente aprovado com "aprovado". Quatro arquivos tasks.md aprovados pelo usuário em 2026-12-26 com "Aprovado, inicie a fase de implementação". Serviço HTTP independente, descrição manual, busca delegada, filtros e ordenação de datas implementados com commits locais. Resolução de URL limitada a vagas indexadas. Matching por evidências implementado; validação comparativa com vagas ordenadas pelo usuário permanece pendente.
- Segurança local P0 testada e registrada. Execução usa exclusivamente JOBRENIX_TEST_DATABASE_URL. Amostra de links cancelada pelo usuário. Referência ordenada de matching ainda pendente.


- Feature `resume-template-job-data`: spec aprovada (`2026-12-23 - user: "OK, aprovada"`), design e tasks (`28` tarefas em 5 fases) criados e validados; aguardando aprovação de `tasks.md` para EXECUTE.
