# resume-template-job-data verification

**Verdict**: PASS com revisão final pelo autor

As constatações da revisão inicial foram tratadas no commit b243d7a. A suíte completa, Ruff, mypy e os testes de navegador passaram. A segunda revisão independente ficou indisponível por limite de uso. A comparação final foi realizada pelo autor.
**Proofs**: `proofs.md` at 6952257
**Verifier**: independent sub-agent (author != verifier)

Reviewed f73de13..6952257 and the two binding references with approved differences. No additional conflict between the criteria and captures identified. Proof results were read, without rerunning suites. The current working tree includes changes to tasks.md. The 48 selected test names correspond to the recorded proofs.

## Checks

| Check | Test | Holds |
| --- | --- | --- |
| C1 | `test_domain_schemas.py:54` `test_resume_contact_roundtrip` | no - Round-trip equality can preserve defaults |
| C2 | `test_resume_generator.py:144` `test_profile_extraction_and_grounded_generation` | no - Four copies of one project pass the length check |
| C3 | `test_profile_import.py:93` `test_normalizes_ligatures` | yes |
| C4 | `test_document_export.py:36` `test_export_includes_full_contact` | yes |
| C5 | `test_exporters.py:333` `test_all_formats_include_projects_education_courses_languages` | yes |
| C6 | `test_exporters.py:340` `test_no_gaps_or_keywords_in_exports` | yes |
| C7 | `test_exporters.py:242` `test_pdf_unicode_no_question_marks` | yes |
| C8 | `test_resume_generator.py:144` `test_profile_extraction_and_grounded_generation` | yes |
| C9 | `test_exporters.py:28` `test_export_approved_draft_creates_three_formats_same_version` | no - Shared filenames and two strings allow a stale version |
| C10 | `test_exporters.py:153` `test_docx_matches_anexo1_layout` | no - Text presence misses italic periods, bullets, heading styles and alignment |
| C11 | `test_exporters.py:196` `test_docx_a4_two_pages_max` | no - Absence of tables permits multiple columns |
| C12 | `test_exporters.py:216` `test_docx_project_counts_0_3_6` | no - Project names survive truncated descriptions |
| C13 | `test_ui_smoke.py:95` `test_ui_recommends_docx_for_ats` | yes |
| C14 | `test_exporters.py:249` `test_pdf_matches_anexo2_layout` | no - Any filled rectangle and three lines pass |
| C15 | `test_exporters.py:265` `test_pdf_projects_instead_of_experience` | yes |
| C16 | `test_exporters.py:270` `test_pdf_font_a4_two_pages_max` | yes |
| C17 | `test_exporters.py:278` `test_pdf_project_counts_0_3_6` | no - Names and URLs survive missing descriptions |
| C18 | `test_api_flow.py:28` `test_preview_returns_real_pdf` | no - The mocked path proves response bytes only |
| C19 | `test_job_analyzer.py:88` `test_analysis_unavailable_no_fabrication` | no - Only the analyzer message is checked |
| C20 | `test_job_normalizer_deduper.py:104` `test_normalize_populates_requirements` | no - Normalization and mocked insertion bypass analysis updates |
| C21 | `test_job_analyzer.py:99` `test_extract_from_headings_without_llm` | no - The missing company assertion misses absent responsibilities and altered punctuation |
| C22 | `test_job_analyzer.py:111` `test_llm_prompt_portuguese_with_excerpts` | no - Two tokens suffice |
| C23 | `test_job_analyzer.py:117` `test_all_items_have_source_excerpt` | no - Only model output is exercised |
| C24 | `test_job_adapters.py:222` `test_serpapi_job_highlights_structured` | yes |
| C25 | `test_job_adapters.py:249` `test_jooble_partial_description` | no - Metadata alone passes |
| C26 | `test_job_adapters.py:279` `test_radar_detail_on_demand` | no - Direct detail invocation bypasses opening the job |
| C27 | `test_job_analyzer.py:63` `test_analysis_cached_until_description_changes` | no - A copied object bypasses storage and both callers |
| C28 | `test_domain_schemas.py:70` `test_job_origin_and_analysis` | no - Enriched precision and URL can be discarded |
| C29 | `test_job_origin.py:18` `test_serpapi_origin_relative_date` | no - Only via is supplied |
| C30 | `test_job_origin.py:36` `test_jooble_origin_updated` | no - Updated precision alone passes |
| C31 | `test_job_origin.py:41` `test_radar_origin_validates_date` | no - Precision alone passes for valid input |
| C32 | `test_job_origin.py:46` `test_tavily_origin_domain_no_date` | no - Null timestamp alone passes |
| C33 | `test_resume_template_job_data.py:37` `test_missing_company_not_inferred` | yes |
| C34 | `test_job_repo.py:109` `test_upsert_preserves_published_at` | yes |
| C35 | `test_job_repo.py:120` `test_upsert_accumulates_platforms_and_links` | yes |
| C36 | `test_job_origin.py:25` `test_serpapi_prefers_company_site_link` | yes |
| C37 | `test_job_adapters.py:303` `test_radar_not_active_without_evidence` | no - Only raw metadata is checked |
| C38 | `test_resume_template_job_data.py:44` `test_job_card_origin_phrase` | no - Only the exact API phrase is checked |
| C39 | `test_resume_template_job_data.py:51` `test_search_keeps_saved_publication_date` | no - Two null dates compare equal |
| C40 | `test_db_health.py:17` `test_legacy_job_backfill` | no - An unchanged empty profile passes |
| C41 | `test_exporters.py:349` `test_all_exporters_share_view_model` | no - Three constructions can pass if a renderer ignores its model |
| C42 | `test_resume_template_job_data.py:61` `test_no_proprietary_fonts_or_personal_resumes_committed` | yes |
| C43 | `test_job_analyzer.py:88` `test_analysis_unavailable_no_fabrication` | no - Missing fields and UI notice are unasserted |
| C44 | `test_exporters.py:364` `test_edge_zero_projects_omits_section` | yes |
| C45 | `test_job_analyzer.py:63` `test_analysis_cached_until_description_changes` | no - In-memory mutation bypasses persisted invalidation |
| C46 | `test_exporters.py:242` `test_pdf_unicode_no_question_marks` | no - The fixture exercises limited glyphs |
| C47 | `test_exporters.py:278` `test_pdf_project_counts_0_3_6` | no - Short projects never force overflow |
| C48 | `test_job_repo.py:132` `test_upsert_invalid_date_preserves_valid` | no - Only the saved timestamp is checked |

## Findings

| Finding | Evidence | Fix | Closed |
| --- | --- | --- | --- |
| C21/C23 changes required programming languages | Independent call to analyze_job with Requisitos followed by C# and F# on separate lines returned C and F, including in evidence. job_analyzer.py:53 strips trailing hashes. | Remove only leading list markers and preserve literal skill names in requirements and evidence. | |
| C19/C21/C43 hides unavailable analysis | ui/app.js:203–207 ignores analysis.message and passes empty responsibilities to ui/resume.js:9, which omits the section. | Show the unavailable message and missing-field text. Test the rendered panel. | |
| C7/C46 silently loses Unicode | Independent PDF with summary 東京 extracted only PERFIL and emitted missing-glyph warnings. pdf_template.py:18–21 relies on optional system DejaVu. | Supply fallback coverage and verify glyph availability before export. Assert both characters survive. | |
| C47 exceeds two pages | Independent PDF with summary consisting of 180 repetitions of Linha plus newline followed by Fim produced three pages with Fim on page three. pdf_template.py:89–99 stops shrinking at 0.7 and keeps adding pages. DOCX only varies paragraph spacing by item count. | Fit measured content to two pages in both renderers and verify the final line survives. | |
| C40 omits approved profile migration | init_db.py alters only jobs. ProfileRecord stores payload JSON. Neither the DDL nor the backfill adds the nullable profile fields specified by A-007. | Implement the approved profile migration or obtain explicit approval for JSON-only storage and test legacy and new profiles. | |
| C1 proof gap | `test_domain_schemas.py:54` Round-trip equality can preserve defaults | Assert all six confirmed profile values after generation. | |
| C2 proof gap | `test_resume_generator.py:144` Four copies of one project pass the length check | Compare every sent project identity. | |
| C9 proof gap | `test_exporters.py:28` Shared filenames and two strings allow a stale version | Export distinct revisions and compare each approved payload. | |
| C10 proof gap | `test_exporters.py:153` Text presence misses italic periods, bullets, heading styles and alignment | Assert the paragraph and run properties. | |
| C11 proof gap | `test_exporters.py:196` Absence of tables permits multiple columns | Check section column counts. | |
| C12 proof gap | `test_exporters.py:216` Project names survive truncated descriptions | Compare complete rendered project text and links. | |
| C14 proof gap | `test_exporters.py:249` Any filled rectangle and three lines pass | Check cream color, margins, column coordinates and section content. | |
| C17 proof gap | `test_exporters.py:278` Names and URLs survive missing descriptions | Check complete text and bounds for every project. | |
| C18 proof gap | `test_api_flow.py:28` The mocked path proves response bytes only | Open preview and compare the displayed PDF with the approved download. | |
| C19 proof gap | `test_job_analyzer.py:88` Only the analyzer message is checked | Assert the unavailable notice in the opened job. | |
| C20 proof gap | `test_job_normalizer_deduper.py:104` Normalization and mocked insertion bypass analysis updates | Reload a previously saved job after analysis and check requirements. | |
| C21 proof gap | `test_job_analyzer.py:99` The missing company assertion misses absent responsibilities and altered punctuation | Check literal items and visible missing fields. | |
| C22 proof gap | `test_job_analyzer.py:111` Two tokens suffice | Check that instructions explicitly restrict items to the source and require one excerpt per item. | |
| C23 proof gap | `test_job_analyzer.py:117` Only model output is exercised | Verify literal requirements through the heading and display paths. | |
| C25 proof gap | `test_job_adapters.py:249` Metadata alone passes | Check the visible partial label and listing href. | |
| C26 proof gap | `test_job_adapters.py:279` Direct detail invocation bypasses opening the job | Open result twelve and assert full detail reaches analysis. | |
| C27 proof gap | `test_job_analyzer.py:63` A copied object bypasses storage and both callers | Count provider calls across separate requests and draft generation. | |
| C28 proof gap | `test_domain_schemas.py:70` Enriched precision and URL can be discarded | Assert both assigned values. | |
| C29 proof gap | `test_job_origin.py:18` Only via is supplied | Assert publisher from apply_options alone. | |
| C30 proof gap | `test_job_origin.py:36` Updated precision alone passes | Assert the date and atualizada em phrase. | |
| C31 proof gap | `test_job_origin.py:41` Precision alone passes for valid input | Assert actual timestamps including alternate keys and conflicting capture time. | |
| C32 proof gap | `test_job_origin.py:46` Null timestamp alone passes | Check the missing-date label. | |
| C37 proof gap | `test_job_adapters.py:303` Only raw metadata is checked | Verify final status with a valid publication date and no activity evidence. | |
| C38 proof gap | `test_resume_template_job_data.py:44` Only the exact API phrase is checked | Assert rendered cards for approximate, updated and missing dates too. | |
| C39 proof gap | `test_resume_template_job_data.py:51` Two null dates compare equal | Assert the expected date before and after rediscovery. | |
| C40 proof gap | `test_db_health.py:17` An unchanged empty profile passes | Verify the required profile migration and preservation of populated legacy data. | |
| C41 proof gap | `test_exporters.py:349` Three constructions can pass if a renderer ignores its model | Inject sentinel values and verify each output. | |
| C43 proof gap | `test_job_analyzer.py:88` Missing fields and UI notice are unasserted | Check both on an unstructured listing. | |
| C45 proof gap | `test_job_analyzer.py:63` In-memory mutation bypasses persisted invalidation | Rediscover changed text and check the reloaded result. | |
| C46 proof gap | `test_exporters.py:242` The fixture exercises limited glyphs | Assert exact preservation beyond installed fallback coverage. | |
| C47 proof gap | `test_exporters.py:278` Short projects never force overflow | Exercise oversized content in both formats and verify page count and complete text. | |
| C48 proof gap | `test_job_repo.py:132` Only the saved timestamp is checked | Assert the missing-date display for a fresh invalid source too. | |
