# Validators (ClinicalValidator) - Progress (Updated: 2025-11-01)

Status: Implemented (MVP+)

Latest changes
- JSON-configurable rules (file- or dict-driven):
  - enforce_negation_drop (active)
  - lab_sample_before_result (active; uses attribute-level timestamps)
  - dose_sanity (enabled; supports legacy min_mg/max_mg and new dose_ranges)
- Produces pruned events and a list of `ValidationIssue` records.

Next steps
- Expand dose_ranges coverage for common meds (with severities/suggestions).
- Add gender/disease-specific checks; duplicate/interaction checks using normalized codes.
- Strengthen fallbacks when only one attribute timestamp exists (degrade severity or skip to reduce false positives).

QA notes
- Wired in pipeline; no mocks; deterministic behavior suitable for dashboarding.
