# Hybrid Extractor - Progress (Updated: 2025-11-01)

Status: Implemented (enhanced)

Latest changes
- Relations linking and neg/spec filtering integrated.
- Medication normalization (drug_norm + ATC) and dose standardization to mg.
- Laboratory flow via `extract_labs` (LOINC normalization + unit canonicalization).
- Analyte-aware lab conversions: `UnitConverter.try_convert_lab(analyte, value, unit)` applied to produce value_std/unit_std.
- Maintainability cleanup: normalization unified through `SemanticNormalizer` (removed direct ATC lookup duplication).
- Default sentence-level exclusions applied via `EXCLUSION_SETTINGS` for robust filtering.
- Remove-patterns config: optional `config/remove_patterns.json` to drop candidates by global/section context patterns.

Next steps
- Attach temporal mapping; expand lab patterns and analyte-specific conversions tables.

QA notes
- Modular, no spaghetti; minor risks addressed; integration tests pass on CPU with demo catalogs.
