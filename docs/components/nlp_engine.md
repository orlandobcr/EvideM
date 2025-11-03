# NLP Engine - Progress (Updated: 2025-11-01)

Status: Implemented (baseline+)

Latest changes
- Added negation/speculation extractor (clinical trials neg/spec NER).
- Optional CHEM detectors with guardrails:
  - Section gating (e.g., only in "medicacion").
  - Minimum score threshold (THRESHOLDS.chem_min_score).
  - Catalog checker (ATC) when required.
- Windowed inference for long texts; label mapping helpers.

Next steps
- Calibrate thresholds; evaluate caching/device selection.

QA notes
- Integration tests run on CPU; no mocks; demo data allowed.
