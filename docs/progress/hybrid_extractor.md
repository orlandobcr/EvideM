# Hybrid Extractor Progress

Status: Complete (Phase 1)

Highlights:
- Merges regex medication records with HF NER spans
- Confidence fusion boosts agreement cases
- Produces unified  items with spans, context, evidence
- New: Laboratory extraction via `extract_labs` with LOINC normalization and unit canonicalization

Tests:
- Integration: medications and labs (no mocks)
- New: `tests/integration/test_hybrid_labs_integration.py`

Next:
- Refine laboratory patterns and add analyte-specific conversions; extend to procedures
