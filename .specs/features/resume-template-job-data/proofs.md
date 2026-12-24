# resume-template-job-data proofs

**HEAD**: 6952257
**Tree**: clean
**Shell**: /bin/sh
**Result**: 51 pass, 0 fail

| Check | Proof | Result |
| --- | --- | --- |
| C1 | `run unit / tests/unit/test_domain_schemas.py::test_resume_contact_roundtrip PASSED` | pass |
| C2 | `run unit / tests/unit/test_resume_generator.py::test_profile_extraction_and_grounded_generation PASSED` | pass |
| C3 | `run unit / tests/unit/test_profile_import.py::test_normalizes_ligatures PASSED` | pass |
| C4 | `run unit / tests/unit/test_document_export.py::test_export_includes_full_contact PASSED` | pass |
| C5 | `run unit / tests/unit/test_exporters.py::test_all_formats_include_projects_education_courses_languages PASSED` | pass |
| C6 | `run unit / tests/unit/test_exporters.py::test_no_gaps_or_keywords_in_exports PASSED` | pass |
| C7 | `run unit / tests/unit/test_exporters.py::test_pdf_unicode_no_question_marks PASSED` | pass |
| C8 | `run unit / tests/unit/test_resume_generator.py::test_profile_extraction_and_grounded_generation PASSED` | pass |
| C9 | `run unit / tests/unit/test_exporters.py::test_export_approved_draft_creates_three_formats_same_version PASSED` | pass |
| C10 | `run unit / tests/unit/test_exporters.py::test_docx_matches_anexo1_layout PASSED` | pass |
| C11 | `run unit / tests/unit/test_exporters.py::test_docx_a4_two_pages_max PASSED` | pass |
| C12 | `run unit / tests/unit/test_exporters.py::test_docx_project_counts_0_3_6 PASSED` | pass |
| C13 | `run integration / tests/integration/test_ui_smoke.py::test_ui_recommends_docx_for_ats PASSED` | pass |
| C14 | `run unit / tests/unit/test_exporters.py::test_pdf_matches_anexo2_layout PASSED` | pass |
| C15 | `run unit / tests/unit/test_exporters.py::test_pdf_projects_instead_of_experience PASSED` | pass |
| C16 | `run unit / tests/unit/test_exporters.py::test_pdf_font_a4_two_pages_max PASSED` | pass |
| C17 | `run unit / tests/unit/test_exporters.py::test_pdf_project_counts_0_3_6 PASSED` | pass |
| C18 | `run integration / tests/integration/test_api_flow.py::test_preview_returns_real_pdf PASSED` | pass |
| C19 | `run unit / tests/unit/test_job_analyzer.py::test_analysis_unavailable_no_fabrication PASSED` | pass |
| C20 | `run unit / tests/unit/test_job_normalizer_deduper.py::test_normalize_populates_requirements PASSED` | pass |
| C21 | `run unit / tests/unit/test_job_analyzer.py::test_extract_from_headings_without_llm PASSED` | pass |
| C22 | `run unit / tests/unit/test_job_analyzer.py::test_llm_prompt_portuguese_with_excerpts PASSED` | pass |
| C23 | `run unit / tests/unit/test_job_analyzer.py::test_all_items_have_source_excerpt PASSED` | pass |
| C24 | `run unit / tests/unit/test_job_adapters.py::test_serpapi_job_highlights_structured PASSED` | pass |
| C25 | `run unit / tests/unit/test_job_adapters.py::test_jooble_partial_description PASSED` | pass |
| C26 | `run unit / tests/unit/test_job_adapters.py::test_radar_detail_on_demand PASSED` | pass |
| C27 | `run unit / tests/unit/test_job_analyzer.py::test_analysis_cached_until_description_changes PASSED` | pass |
| C28 | `run unit / tests/unit/test_domain_schemas.py::test_job_origin_and_analysis PASSED` | pass |
| C29 | `run unit / tests/unit/test_job_origin.py::test_serpapi_origin_relative_date PASSED` | pass |
| C30 | `run unit / tests/unit/test_job_origin.py::test_jooble_origin_updated PASSED` | pass |
| C31 | `run unit / tests/unit/test_job_origin.py::test_radar_origin_validates_date PASSED` | pass |
| C32 | `run unit / tests/unit/test_job_origin.py::test_tavily_origin_domain_no_date PASSED` | pass |
| C33 | `run integration / tests/integration/test_resume_template_job_data.py::test_missing_company_not_inferred PASSED` | pass |
| C34 | `run integration / tests/integration/test_job_repo.py::test_upsert_preserves_published_at PASSED` | pass |
| C35 | `run integration / tests/integration/test_job_repo.py::test_upsert_accumulates_platforms_and_links PASSED` | pass |
| C36 | `run unit / tests/unit/test_job_origin.py::test_serpapi_prefers_company_site_link PASSED` | pass |
| C37 | `run unit / tests/unit/test_job_adapters.py::test_radar_not_active_without_evidence PASSED` | pass |
| C38 | `run integration / tests/integration/test_resume_template_job_data.py::test_job_card_origin_phrase PASSED` | pass |
| C39 | `run integration / tests/integration/test_resume_template_job_data.py::test_search_keeps_saved_publication_date` | pass |
| C40 | `run integration / tests/integration/test_db_health.py::test_legacy_job_backfill PASSED` | pass |
| C41 | `run unit / tests/unit/test_exporters.py::test_all_exporters_share_view_model PASSED` | pass |
| C42 | `run integration / tests/integration/test_resume_template_job_data.py::test_no_proprietary_fonts_or_personal_re` | pass |
| C43 | `run unit / tests/unit/test_job_analyzer.py::test_analysis_unavailable_no_fabrication PASSED` | pass |
| C44 | `run unit / tests/unit/test_exporters.py::test_edge_zero_projects_omits_section PASSED` | pass |
| C45 | `run unit / tests/unit/test_job_analyzer.py::test_analysis_cached_until_description_changes PASSED` | pass |
| C46 | `run unit / tests/unit/test_exporters.py::test_pdf_unicode_no_question_marks PASSED` | pass |
| C47 | `run unit / tests/unit/test_exporters.py::test_pdf_project_counts_0_3_6 PASSED` | pass |
| C48 | `run integration / tests/integration/test_job_repo.py::test_upsert_invalid_date_preserves_valid PASSED` | pass |
| Build | `bash -c 'set -a && . ./.env && set +a && export DATABASE_URL="${DATABASE_URL%/*}/jobrenix_spec_1223" && .venv/` | pass |
| Build | `bash -c 'set -a && . ./.env && set +a && export DATABASE_URL="${DATABASE_URL%/*}/jobrenix_spec_1223" && .venv/` | pass |
| Build | `bash -c 'set -a && . ./.env && set +a && export DATABASE_URL="${DATABASE_URL%/*}/jobrenix_spec_1223" && .venv/` | pass |

## Output

`Run unit` - exit 0

```
tests/unit/test_resume_validator.py::test_gap_without_evidence_stays_separate_not_skill PASSED
tests/unit/test_skill_loader.py::test_skill_loader_reads_version_and_hash PASSED
tests/unit/test_smoke.py::test_scaffold_imports PASSED
tests/unit/test_source_base.py::test_sanitize_parameters_redacts_sensitive_keys PASSED
tests/unit/test_source_base.py::test_run_source_search_skips_unconfigured PASSED
tests/unit/test_source_base.py::test_run_source_search_handles_error PASSED
tests/unit/test_source_base.py::test_normalize_source_error_redacts_api_secrets PASSED
tests/unit/test_source_base.py::test_run_source_search_success PASSED
tests/unit/test_workspace.py::test_resolve_workspace_creates_dirs PASSED
tests/unit/test_workspace.py::test_enforce_workspace_path_allows_child PASSED
tests/unit/test_workspace.py::test_enforce_workspace_path_blocks_traversal PASSED
tests/unit/test_workspace.py::test_enforce_workspace_path_blocks_absolute_outside PASSED
tests/unit/test_workspace.py::test_enforce_workspace_path_blocks_symlink_escape PASSED

============================= 108 passed in 22.35s =============================
```

`Run integration` - exit 0

```
tests/integration/test_skill_audit.py::test_skill_execution_audit_registred PASSED
tests/integration/test_skill_audit.py::test_export_audit_registred PASSED
tests/integration/test_ui_smoke.py::test_index_served PASSED
tests/integration/test_ui_smoke.py::test_ui_assets_served PASSED
tests/integration/test_ui_smoke.py::test_search_form_uses_selectors_and_default_limit PASSED
tests/integration/test_ui_smoke.py::test_step_navigation_and_upload PASSED
tests/integration/test_ui_smoke.py::test_review_precedes_approval_and_download PASSED
tests/integration/test_ui_smoke.py::test_jobs_list_endpoint_contract PASSED
tests/integration/test_ui_smoke.py::test_jobs_search_endpoint_contract PASSED
tests/integration/test_ui_smoke.py::test_drafts_generate_endpoint_contract PASSED
tests/integration/test_ui_smoke.py::test_applications_approve_endpoint_contract PASSED
tests/integration/test_ui_smoke.py::test_ui_recommends_docx_for_ats PASSED
tests/integration/test_workflow_resume.py::test_workflow_resume_is_idempotent PASSED

============================= 61 passed in 36.94s ==============================
```
