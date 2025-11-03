# Core (entities, contracts, constants) - Progress (Updated: 2025-11-01)

Status: Completed

Latest changes
- Thresholds for neg/spec and CHEM gating added.
- Default EXCLUSION_SETTINGS set to sentence-level with optional window.

Next steps
- None for Phase 1; minor constant tuning as needed.

QA notes
- Modular and typed (dataclasses + enums + Pydantic DTOs).
- Coherent with architecture; no duplication or spaghetti.
- No mocks/dummies used in main flows; demo data allowed only in tests.
