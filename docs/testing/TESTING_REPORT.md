# EvideM Testing Report

Last updated: current sprint

Executive summary
- Test status: 85 passed, 0 failed, 7 warnings (CPU)
- Approx runtime: ~3.5 minutes on CPU with Hugging Face pipelines cached
- Coverage: ~85% total (see pytest-cov summary)
- Philosophy: No mocks. We exercise real models, real regex rules, real catalogs, and the end-to-end pipeline/CLI.

Guiding principles
- No mocks: All tests run against actual implementations and realistic demo data. Where models are required, we use the true HF pipelines (downloaded/cached locally).
- Config-driven verification: Many behaviors are controlled via JSON (thresholds, validators, temporal TLINK cues, packs). Tests avoid hardcoding fragile internals and respect that config may change without code edits.
- Tester role boundaries: When a discrepancy arises between tests and main-dev code, tests adapt unless the discrepancy is clearly a bug; in that case we report to main dev.
- Clinical robustness over brittle assertions: Assertions favor semantic outcomes (e.g., normalization present, unit_std canonicalized, TLINKs deduplicated) rather than exact spans/probabilities.

Suite structure and scopes
- Unit tests: Focus on narrow, deterministic functionality with minimal dependencies (e.g., unit conversion, semantic normalization lookups, temporal parsing primitives, regex grouping/exclusions).
- Integration tests: Validate multi-component cooperation (hybrid extraction, NLP windowing, neg/spec filtering, relation linking, temporal attachment, TLINK inference, packs, validator).
- End-to-end/CLI: Run the batch extractor script across sample notes to verify outputs and QA summaries, using catalogs’ default seeds.

Components and what we test (and why)

1) Preprocessor (src/extractors/preprocessor.py)
- Why: Text normalization quality directly impacts regex and NLP. OCR artifacts and section detection must be stable.
- What we test:
  - Section detection and content extraction for multiple headers
  - OCR artifact cleanup (page numbers, separators, bullets)
  - Custom config behavior: when detect_sections is off, full_text section is present
- Files: tests/unit/test_preprocessor.py

2) RegexEngine (src/extractors/regex_engine.py)
- Why: It’s the backbone for pattern-based extraction and grouping. Exclusions must be reliable at sentence scope; grouping must not coalesce different entities.
- What we test:
  - Medication grouping: flush previous med when encountering a new drug_name
  - Context/exclusion behavior: sentence vs window scopes; accent-insensitive matching
  - Lab grouping across newlines (robust value–name pairing)
- Files: tests/unit/test_regex_engine.py, tests/unit/test_regex_engine_context_exclusion.py, tests/integration/test_lab_grouping_newlines.py

3) NLP Engine (src/extractors/nlp_engine.py)
- Why: Clinical NER powers attributes (dose, route, frequency), temporal spans, neg/spec cues; windowing required for long text.
- What we test:
  - Windowing and stride logic yields reasonable spans across large inputs
  - Med-attribute spans appear near drug tokens (Dose, Route, Frequency)
  - General UMLS7 spans exist over common pathology terms
  - Negation/speculation spans detected
  - CHEM spans with guardrails (section gating/catalog checker) reduce false positives
- Files: tests/integration/test_nlp_engine_integration.py, tests/integration/test_nlp_engine_advanced.py
- Notes: Requires network/cache for HF models; set MODEL_DEVICE=cpu for consistent runs.

4) HybridExtractor (src/extractors/hybrid_extractor.py)
- Why: Orchestrates regex+NLP fusion, neg/spec filtering, relation linking, semantic normalization, and unit conversion.
- What we test:
  - Neg/spec reduces confidence or removes candidates
  - Relation linking associates medications with nearby attributes
  - Medication normalization (drug_norm, ATC) attached when catalog hits
  - Dose standardization to mg (dose_value_std, dose_unit_std)
  - Lab normalization (test_norm, loinc) and unit canonicalization plus analyte-aware conversions (e.g., glucose mmol/L↔mg/dL)
  - Remove patterns applied post-merge
- Files: tests/integration/test_hybrid_extractor_neg_spec.py, tests/integration/test_relation_and_catalog_integration.py, tests/integration/test_hybrid_normalization.py, tests/integration/test_hybrid_labs_integration.py

5) SemanticNormalizer (src/normalizers/semantic_normalizer.py)
- Why: Catalog-backed normalization to canonical names and codes.
- What we test:
  - Med normalization returns norm + ATC when present
  - Lab normalization returns norm + LOINC + unit candidates
- Files: tests/unit/test_semantic_normalizer_labs.py

6) UnitConverter (src/normalizers/unit_converter.py)
- Why: Standardization of dose units and lab units is essential for clinical comparability and validator rules.
- What we test:
  - Dose unit normalization mcg/µg/ug↦mg, g↦mg
  - Lab unit canonicalization (mg/dL, mmol/L, mEq/L, mg/L, IU/L, etc.) case-insensitive
  - Analyte-aware conversions: glucose, cholesterol, triglycerides; creatinine µmol/L↔mg/dL; identity maps for PSA/TSH/CRP; electrolytes mmol/L↔mEq/L 1:1
  - Edge cases: comma decimals, unknown units, case variants
- Files: tests/unit/test_unit_converter.py, tests/unit/test_unit_converter_edge_cases.py, tests/unit/test_unit_converter_analyte_conversions.py, tests/unit/test_unit_converter_electrolytes_and_identities.py

7) TemporalEngine (src/temporal/temporal_engine.py)
- Why: Temporal info underpins timelines and TLINK reasoning; needs robust Spanish parsing.
- What we test:
  - Numeric and literal dates, including month abbreviations
  - Periods “del X al Y” with numeric and literal months
  - Relative cues with DCT (ayer/hoy/mañana)
  - Durations/frequencies (cada N días)
  - Month-year and year-only granularity with proper value anchoring
  - Anchor cues (ingreso/egreso/epicrisis) soft-checked; cadence cues (semanal/mensual) treated as relative forms
- Files: tests/unit/test_temporal_engine.py, tests/unit/test_temporal_engine_cadence_anchors.py

8) TLINK Engine (src/temporal/tlink_engine.py)
- Why: Infers BEFORE/AFTER/OVERLAP relations based on lexical cues and lab order-result heuristics; config-driven.
- What we test:
  - Lab order BEFORE result link when available
  - Lexical cues BEFORE/AFTER/OVERLAP within sentence scope; deduplication of links
  - Configurable cues loaded from src/temporal/config.json and custom dicts
- Files: tests/unit/test_tlink_engine.py, tests/unit/test_tlink_engine_config.py

9) Pipeline (src/pipeline/extraction_pipeline.py)
- Why: End-to-end orchestration surface for all major features: preprocessing, hybrid extraction, temporal attach, TLINKs, validator, and disease packs.
- What we test:
  - Medication and lab events emitted with attributes and evidence
  - Temporal MVP attaches month/year granularity when present
  - TLINKs present and version metadata flags set (temporal_mvp, tlinks_mvp)
  - Validator issues emitted for configured rules (e.g., negation drop, lab sample/result scaffolding, dose sanity) where applicable
  - Plausible-range validator test is config-aware (does not require an issue if thresholds/units don’t trigger)
  - Packs: manual forcing and auto-detection (HTA_DM) reflected in version.packs_loaded
  - Diagnoses and procedures (new): pipeline emits condition and procedure events; normalization present (dx_norm/icd10/snomed for conditions; proc_norm/snomed for procedures); performed_on added for procedures
  - Attribute-level times (new): labs attach sample_time/result_time, procedures attach performed_on; validator lab ordering uses these when present; duplicate_lab_result reported when two results share same LOINC and result_time
- Files: tests/integration/test_pipeline_end_to_end.py, tests/integration/test_pipeline_temporal_and_tlinks.py, tests/integration/test_pipeline_tlinks_cues.py, tests/integration/test_pipeline_links_schema.py, tests/integration/test_pipeline_validator_issues.py, tests/integration/test_packs_manual_forcing_hta_dm.py, tests/integration/test_packs_auto_hta_dm.py, tests/integration/test_pipeline_validator_plausible_ranges.py, tests/integration/test_pipeline_conditions_procedures.py, tests/integration/test_pipeline_validator_duplicate_lab.py

10) CLI / smoke (scripts/extract_folder.py)
- Why: Operational smoke path processing folders of notes with default seeds and optional toggles.
- What we test:
  - CLI runs end-to-end, outputs JSONs, and uses default seed catalogs when explicit paths aren’t given
  - Summary flags produce QA metrics for quick inspection
- Files: tests/integration/test_cli_extract_folder.py, tests/integration/test_cli_default_seeds.py

Disease packs and signals (HTA/DM)
- HTA_DM pack includes lab patterns for HbA1c, glucosa, LDL, HDL, colesterol, triglicéridos, and BP phrases; verified via pipeline tests that:
  - Manual forcing includes HTA_DM in packs_loaded
  - Auto-detection includes HTA_DM when enough signals present

Configuration-driven behavior covered by tests
- Thresholds (src/config/thresholds.json): med_attr_min_score, chem thresholds, bonuses/penalties
- Validator rules (src/config/validators.json): enforce_negation_drop, lab_sample_before_result, dose_sanity ranges; plausible-range checks for common HTA/DM analytes
- TLINK cues (src/temporal/config.json): before/after/overlap cues; spacing and diacritic variants
- Exclusion settings (src/core/constants.py EXCLUSION_SETTINGS): default sentence scope

Non-mock data and reproducibility
- HF pipelines are real. To avoid flakiness:
  - Use MODEL_DEVICE=cpu to standardize runtime
  - Cache models locally before running CI for the first time
- Catalogs: Minimal ATC/LOINC seed JSONs under catalogs/data are used by default; extend these for higher normalization rates.

How to run
- Full suite:
  - PYTHONPATH=$(pwd) MODEL_DEVICE=cpu python -m pytest -q
- With coverage (configured in pyproject):
  - python -m pytest
- CLI smoke:
  - python scripts/extract_folder.py --input ./samples/notes --output ./out --summary
  - Optional: --no-temporal, --no-validator, --no-tlinks for component isolation

Warnings and performance notes
- HF-related deprecations and tensor libs may emit warnings; currently harmless
- First run downloads models; subsequent runs are faster
- Longest tests: integration tests invoking NLP on full texts; windowing mitigates OOM risk

Known gaps and next steps
- Expand validator ranges (biomarker plausible ranges) and add deterministic positive/negative tests keyed to unit_std
- Add more disease packs and corresponding tests (ERC/VIH overlays)
- Cross-sentence TLINK heuristics and richer temporal NER+rules merging
- RelationExtractor enhancements for route/frequency canonicalization assertions
- Broader LOINC/ATC catalogs to improve normalization hit rate

Changelog of tests authored/updated in this sprint
- New:
  - tests/integration/test_pipeline_validator_plausible_ranges.py (config-aware)
  - tests/unit/test_temporal_engine_cadence_anchors.py (soft checks for cadence/anchor cues)
  - tests/unit/test_semantic_normalizer_dx_proc.py (diagnoses/procedures normalization)
  - tests/unit/test_temporal_attribute_times.py (attribute-level times for labs/procedures)
  - tests/integration/test_pipeline_conditions_procedures.py (condition/procedure events with normalization and performed_on)
  - tests/integration/test_pipeline_validator_duplicate_lab.py (duplicate lab result and lab ordering with attribute times)
- Updated/adapted prior (highlights):
  - tests/integration/test_hybrid_labs_integration.py (accept mmol/L or mg/dL equivalents)
  - tests/unit/test_regex_engine_context_exclusion.py (adjusted to sentence/window behavior)
  - tests/integration/test_cli_extract_folder.py (Pydantic v2 compliant; un-xfail after pipeline fix)

Troubleshooting
- If tests hang on model downloads, prefetch models or run once interactively
- If coverage warns about wrong package, pyproject.toml already points --cov=src
- If exclusion behavior seems off, check EXCLUSION_SETTINGS in src/core/constants.py and pattern configs

Appendix: Environment tips
- Set HF_HOME to a persistent cache directory to avoid re-downloading
- Ensure Python 3.12 compatible deps; Pydantic v2 in pipeline is already handled (model_dump, model_dump_json)

## Sprint A Addendum (updated)
- Latest run: 99 passed, 0 failed, 7 warnings (~4m15s on CPU).
- Added strict validator contract tests (rule_name and severity checks).
- Added event schema contract test for condition/procedure.
- Added LOINC alias tests for glucemia/glucose variants and unit_candidates presence.
- All previously filed Sprint A defects marked RESOLVED; see docs/testing/DEFECTS_SPRINT_A.md.

# Latest Run Update

- Date: now
- Command: PYTHONPATH=$(pwd) MODEL_DEVICE=cpu python -m pytest -q
- Result: 104 passed, 0 failed, 7 warnings (~4m14s on CPU)
- Coverage (pytest-cov summary): ~85% overall; note loinc_catalog.py remains ~58% per-file coverage

# Latest Run Update (post validator/gender/disease + TLINK confidence)
- Result: 110 passed, 0 failed, 7 warnings (~4m09s on CPU)
- Added tests:
  - tests/unit/test_clinical_validator_gender_disease.py
  - tests/unit/test_unit_converter_hdl_ldl.py
  - tests/unit/test_tlink_engine_confidence.py
  - tests/integration/test_pipeline_version_catalogs.py
- All green; coverage ~85%. LOINC catalog per-file coverage remains the lowest; targeted tests added incrementally.

## Canonical Disease Enforcement and Contracts Adapter
- Added tests:
  - tests/integration/test_packs_canonical_enforcement.py: rejects non-canonical (CKD) and accepts canonical (ERC) when force mode is used.
  - tests/integration/test_pipeline_from_contracts_adapter.py: verifies ExtractionRequest.from_contracts adapter path runs end-to-end.
- Latest run: passing; packs_loaded reflects canonical codes only; adapter path functional.

# Latest Run Update (Sprint 1+2 verification)
- Result: 135 passed, 0 failed, 7 warnings (~4m43s on CPU)
- Coverage: ~86% overall
- Notes: Procedure breadth (stent/PCI) now passing; canonical disease enforcement, TLINK cues, validator duplicate/interaction rules all green.

# Latest Run Update (post adapter and procedure temporal fixes)
- Date: now
- Command: PYTHONPATH=$(pwd) MODEL_DEVICE=cpu python -m pytest -q
- Result: 137 passed, 0 failed, 7 warnings (~7m07s on CPU)
- Coverage: ~86% overall
- Notes:
  - Contracts adapter (core/contracts → pipeline via from_contracts) verified end-to-end.
  - Procedure attribute-time extraction: performed_on correctly set from dd/mm/yyyy (no year-only fallback).
  - All validator, TLINK cues, catalog versioning metadata, canonical pack enforcement, and breadth normalization tests remain green.
