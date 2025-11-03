# Orchestrator & CLI - Progress (Updated: 2025-11-01)

Status: Implemented (first cut)

Latest changes
- Minimal ExtractionPipeline orchestrates preprocessing → hybrid (meds + labs), attaches TemporalInfo, infers TLINKs, runs ClinicalValidator.
- Response includes version flags: `temporal_mvp`, `validator_mvp`, `tlinks_mvp` and `tlinks_count` for quick inspection.
- Batch CLI `scripts/extract_folder.py` processes folders of .txt to JSON with optional ATC/LOINC catalogs; sentence-level exclusions enabled by default.

Next steps
- Solidify CLI flags/outputs; add README CLI section; add examples.
- Extend pipeline surface for configurable validator rules and temporal options.

QA notes
- Integration tests cover pipeline and CLI end-to-end on CPU; no mocks; demo data allowed.
