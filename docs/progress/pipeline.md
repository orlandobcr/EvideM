# Extraction Pipeline and CLI - Progress

Status: Implemented (first cut)

Highlights:
- Minimal `ExtractionPipeline` orchestrates Preprocessor and HybridExtractor
- Section routing: medicacion and laboratorio with full-text fallback
- Pydantic models: ExtractionRequest/Response and EventOut
- Batch CLI `scripts/extract_folder.py` for smoke runs over folders of .txt files
- Optional ATC/LOINC catalogs; outputs one JSON per input note

Tests:
- Integration: `tests/integration/test_pipeline_end_to_end.py` (no mocks)
- Integration: `tests/integration/test_cli_extract_folder.py` (no mocks)

Next:
- Attach Temporal mapping and Validator passes
- Add CLI flags for temporal and validations, include provenance summaries

## Sprint A: Diagnoses/Procedures MVP and Attribute-level Times

Status: In progress

What’s implemented (per main dev):
- Extraction of diagnoses/procedures after meds/labs; events intended as type "condition" and "procedure".
- Normalization via SemanticNormalizer: dx_norm + icd10/snomed; proc_norm + snomed.
- Attribute-level times via TemporalEngine.extract_attribute_times: labs (sample_time, result_time), procedures (performed_on).
- Validator improvements: ordering prefers attribute times; duplicate_lab_result enabled.

Test outcomes:
- Condition/procedure events: Not observed in pipeline output for common phrases (see defects report #1).
- Attribute-level times: Present but not cue-specific; also returned as date objects (see defects report #2).
- Validator duplicate/order rules: Not firing given qualifying inputs (defects #3 and #4).

Next steps:
- Wire RegexEngine.extract_diagnoses()/extract_procedures() into pipeline; ensure core packs materialized.
- Decide time value type (ISO string recommended) and implement cue-specific parsing.
- Ensure validator uses attribute times and LOINC consistently; normalize types before comparison.

## Catalog Versioning Metadata

- The pipeline publishes catalog metadata under response.version.catalogs.
- Verified minimal schema via tests/integration/test_pipeline_version_catalogs.py:
  - Presence of multiple catalogs (ATC/LOINC/ICD/SNOMED)
  - Each entry includes count; optional quick_hash/hash and alias_collisions supported
- Status: Passing in latest run.
