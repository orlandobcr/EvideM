# Temporal (TemporalEngine & TLINKs) - Progress (Updated: 2025-11-01)

Status: Implemented (MVP+)

Latest changes
- TemporalEngine: Spanish numeric/literal dates, relative cues (ayer/hoy/mañana), durations, frequencies, period ranges ("del X al Y"); anchor_event detection (ingreso/admisión, egreso/epicrisis).
- Literal month support: enero… diciembre + common abbreviations (ene., feb., mar., abr., etc.).
- Period normalization: ranges normalized to period_start/period_end (ISO-8601 strings where resolvable).
- Attribute-level timestamps and granularity (e.g., sample_time/result_time/performed_on + sample_granularity/result_granularity/performed_granularity) emitted and attached to events.
- TLinkEngine: Lab order BEFORE result; lexical cue-based BEFORE/AFTER/OVERLAP; sentence-scoped heuristics; JSON-configurable cue sets; biasing informed by attribute timestamps/granularity.

Next steps
- Attach per-attribute timestamps for additional event types (beyond labs/procedures) as needed; extend lexical cues; refine ISO mapping edge cases.

QA notes
- Integrated via pipeline (TemporalInfo attached per event). TLINKs and validator leverage attribute-level times. Deterministic MVP+ with clear scope; no mocks; demo text acceptable in tests.
