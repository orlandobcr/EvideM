# EvideM - Component Status (Updated: 2025-11-01)

This document reflects the current status of each main component, aligned with the overall Phase 1 progress (~90%). It focuses on what is implemented, latest changes, next steps, and QA notes (no mocks/dummies; demo data allowed).

## 1) Core (entities, contracts, constants)
- Status: Completed
- Latest changes: Thresholds for neg/spec and CHEM gating; default `EXCLUSION_SETTINGS` (sentence-level).
- Next: None for Phase 1; minor constant tuning as needed.
- QA: Modular, typed, coherent with architecture.

## 2) Preprocessor
- Status: Completed
- Latest changes: Whitespace normalization compatible with encoding fixes; OCR artifact cleaning; section detection stable.
- Next: Expand Spanish section synonyms based on field data.
- QA: Unit tests cover encoding/Unicode, sections, OCR, sentence splitting.

## 3) Regex Engine & Patterns
- Status: Completed (continuous enrichment)
- Latest changes: Sentence-level exclusions enabled by default via `EXCLUSION_SETTINGS`.
- Next: Pattern enrichment; add debug-level logging for missing group extraction.
- QA: JSON-driven, modular; unit tests in place; no mocks.

## 4) NLP Engine (HF models)
- Status: Implemented (baseline+)
- Latest changes: Windowed inference; neg/spec model; optional CHEM detectors with gating (section/catalog/score).
- Next: Threshold calibration; potential caching/device tuning.
- QA: Integration tests run on CPU; no mocks; demo data allowed where applicable.

## 5) Relation Extractor (Medication attributes)
- Status: Implemented (initial)
- Latest changes: Proximity + sentence heuristics linking dose/route/form/frequency.
- Next: Heuristic tuning and evidence scoring refinements.
- QA: Focused logic; to be covered by integration tests along hybrid.

## 6) Hybrid Extractor
- Status: Implemented (enhanced)
- Latest changes: Merges regex + NLP; applies relations and neg/spec filtering. Medication normalization (drug_norm + ATC) and dose standardization to mg. Laboratory flow added via `extract_labs` (LOINC + unit canonicalization).
- Next: Unify normalization via `SemanticNormalizer` (remove duplicate catalog lookups); attach temporal mapping.
- QA: Clean decomposition; minor normalization duplication to remove.

## 7) Normalizers
- Status: Implemented (Phase 1 scope)
- Latest changes: `SemanticNormalizer` (ATC & LOINC lookup); `UnitConverter` for mg canonicalization and lab unit canonicalization.
- Next: Analyte-specific conversions in `UnitConverter`; ICD/LOINC/ATC code mapping expansion.
- QA: Unit tests for normalizer (labs) and unit converter pass with demo data.

## 8) Catalogs (ATC, LOINC)
- Status: Implemented
- Latest changes: Wired via `SemanticNormalizer` and used by hybrid meds/labs flows.
- Next: Populate and version catalogs; add alias expansion guidelines and QA checks.
- QA: Demo catalogs used in tests; no mocks; real lightweight JSON.

## 9) Orchestrator & CLI
- Status: Implemented (first cut)
- Latest changes: Minimal `ExtractionPipeline` (`src/pipeline/extraction_pipeline.py`) routes sections → hybrid (meds + labs). Batch CLI (`scripts/extract_folder.py`) processes folders with optional catalogs. Sentence-level exclusions enabled by default.
- Next: Expand pipeline surface (temporal mapping, validators); harden CLI flags and outputs; add README CLI section.
- QA: Integration tests for pipeline and CLI (end-to-end; no mocks).

## 10) Temporal Processing
- Status: Pending
- Latest changes: Temporal spans available from models; not mapped yet to `TemporalInfo`.
- Next: Implement mapping and normalization to `TemporalInfo`; anchor/relative handling.
- QA: Add unit and integration tests once implemented.

## 11) Validators
- Status: Pending
- Latest changes: N/A
- Next: Implement `temporal_consistency`, `dose_range` (mg), `duplicate_detection`; plan ICD/LOINC validation hooks.
- QA: Add rule-level unit tests; integrate into pipeline.

## 12) Benchmarks
- Status: Implemented
- Latest changes: Role-based demos; JSON report output.
- Next: Compare latencies/accuracy; document recommended defaults.
- QA: Demo-based; no mocks; useful for model selection.

## 13) Examples
- Status: Pending
- Latest changes: N/A
- Next: Add minimal examples demonstrating preprocessing + hybrid (meds + labs) on demo text; include normalization and unit conversion.
- QA: Ensure examples are runnable with CPU and no secrets.

## 14) Tests & QA
- Status: Expanded
- Latest changes: Unit tests for preprocessor, regex engine, unit converter, semantic normalizer (labs). Integration tests for NLP engine, hybrid (meds + labs), pipeline and CLI.
- Next: Add tests for temporal mapping and validators; broaden lab analyte coverage.
- QA Policy: No mocks/dummies in main flows; demo data permitted. Coverage configured for `src`.

---

Risk summary and mitigations
- Normalization duplication in hybrid: Unify via `SemanticNormalizer` to prevent drift. 
- Temporal not mapped: Implement minimal mapping to `TemporalInfo` to align outputs with contracts and enable validators.
- Catalog completeness: Ensure catalog versioning and QA before production runs.

Compliance with policy
- No mocks/dummies used in main project tests; demo data used appropriately.
- Modular components; no spaghetti patterns observed.
- No harmful duplication beyond noted normalization path.
