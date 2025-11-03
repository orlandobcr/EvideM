# EvideM - QA Recommendations (2025-11-01)

This document summarizes actionable recommendations to align implementation with plans and best practices, enforce the "no mocks/dummies" policy (demo data allowed), and reduce duplication/spaghetti code.

## 1) Public API and Documentation Alignment
- Keep Quick Start aligned with current modules; add a concise CLI section (usage and flags) when stable.

## 2) Temporal Processing & TLINKs
- Attach per-attribute timestamps (sample/result/procedure/etc.) to TemporalInfo with granularity.
- Extend TLINK cues (previo/antes → BEFORE; posterior/después → AFTER; durante/entre → OVERLAP/INCLUDES) via `src/temporal/config.json`.
- Document temporal behavior limits (MVP) and roadmap in docs/components/temporal.md.

## 3) Validators
- Enable `dose_range` rules post-normalization to mg; add gender/disease-specific checks.
- Leverage TemporalInfo to enforce lab ordering (sample ≤ result) reliably.

## 4) Examples and Fixtures
- Populate `examples/` with runnable demo scripts (meds + labs + temporal + TLINKs + validator) using demo catalogs.
- Keep tests fixture-based (demo JSON); avoid mocks in main flows.

## 5) Dependency Management
- Use `pyproject.toml` as the single source of truth.
- Optionally generate a pinned requirements file for CI.

## 6) Logging and Error Handling
- Add debug log for missing regex groups; ensure traceable provenance in hybrid/pipeline logs.

## 7) Normalization & Catalog QA
- Maintain single normalization path through `SemanticNormalizer`.
- Add QA checks for catalog alias collisions and missing codes; document versioning.

## 8) Benchmarks and Model Selection
- Continue using benchmarks for tradeoff evaluation; document default model choices and expected latencies.

## 9) CI and Quality Gates
- CI to run unit/integration tests, formatting, typing, and linting.
- Enforce no-mock policy in main project tests; demo data permitted.

## QA checklist (quick)
- No mocks/dummies in main flows; demo data OK.
- Modular, single-responsibility components; no spaghetti.
- Single normalization path; no duplicate logic.
- Docs: Global and per-component progress in sync; CLI usage documented.
- Temporal/TLINKs MVP scope clear; validators enabled where reliable.
