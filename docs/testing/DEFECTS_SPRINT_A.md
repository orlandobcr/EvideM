# Sprint A Defects Report

Scope: Diagnoses/Procedures MVP, Attribute-level temporal times, Validator duplicate/order rules
Date: current sprint

Status: RESOLVED (all related tests now pass)

Changes verified:
- Pipeline emits condition/procedure events with normalization and performed_on (ISO).
- Attribute-level times are cue-aware and serialized as ISO strings.
- Validator rules fire as intended: duplicate_lab_result (info) and lab_sample_before_result (warning).
- RegexEngine core packs for diagnoses/procedures materialized; extraction returns matches.
- SemanticNormalizer alias coverage extended (COVID variants).

Strict assertions added:
- tests/integration/test_pipeline_validator_strict.py asserts exact rule_name and expected severity.
- tests/integration/test_pipeline_event_schema_dx_proc.py verifies event schema contract.

Traceability:
- See test files above and full test run: 99 passed, 0 failed.
