# Regex Engine & Patterns - Progress (Updated: 2025-11-01)

Status: Completed (continuous enrichment)

Latest changes
- Sentence-level exclusions enabled by default via `EXCLUSION_SETTINGS` (scope = "sentence").
- JSON-based patterns for medications, labs, procedures; disease-specific (HIV, Cancer).

Next steps
- Enrich patterns; add debug logging for missing groups while keeping performance.

QA notes
- Modular, JSON-driven; unit tests in place; no spaghetti. Exclusion scope/window configurable for tailored filtering.
