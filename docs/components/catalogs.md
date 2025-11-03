# Catalogs (ATC & LOINC & ICD-10 & SNOMED) - Progress (Updated: 2025-11-01)

Status: Implemented (Phase 1)

Latest changes
- ATC, LOINC, ICD-10, and SNOMED seed catalogs wired via `SemanticNormalizer` and hybrid flows (medications, labs, diagnoses, procedures).
- Alias support for lookups; unit candidates provided by LOINC entries.
- Versioning helpers and packs config in place; pipeline.version includes catalogs metadata (counts/hashes/alias collisions).

Next steps
- Broaden ICD-10/SNOMED coverage for high-frequency entities; add more aliases and diacritic-insensitive variants.
- Add QA checks for alias collisions and completeness metrics; assert catalogs metadata presence/shape in CI.

QA notes
- Tests use minimal demo catalogs (JSON) without mocks.
- No spaghetti or duplication; single responsibility via `catalogs/*` modules and `SemanticNormalizer` integration.
