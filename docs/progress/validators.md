# Clinical Validator - Progress

Status: MVP implemented

Rules (JSON-configurable):
- enforce_negation_drop: drops events marked as negated
- lab_sample_before_result: warns when sample time > result time (scaffold)
- dose_sanity: warns when standardized dose (mg) is outside configured ranges per drug

Configuration:
- File: `src/config/validators.json`
- Example:
  {
    "enforce_negation_drop": true,
    "lab_sample_before_result": true,
    "dose_sanity": {
      "metotrexato": { "min_mg": 2, "max_mg": 50 },
      "ibuprofeno": { "min_mg": 100, "max_mg": 800 }
    }
  }

Notes:
- Dose checks use `attributes.dose_value_std` (mg) and `attributes.drug_norm` (fallback: `drug`).
- Issues are recorded with severity=warning and suggestions to verify dose/units.

Next:
- Expand rules gradually (time-aware checks, domain-specific rules) via JSON.

## Sprint A: Duplicate lab results and ordering with attribute times

New/updated rules (per main dev):
- lab_sample_before_result prefers attribute times when present (sample_time, result_time)
- duplicate_lab_result (config-gated) flags multiple lab results with same LOINC and result_time

Test results:
- Given inputs with identical result_time for the same analyte (glucosa), no duplicate issue was emitted.
- Given inverted sample/result times, no ordering issue was emitted.

Known issues (see DEFECTS_SPRINT_A):
- Attribute times likely not fully attached or type-mismatched; validator may be comparing different types (date vs string) or missing LOINC.

Recommendations:
- Normalize time values to a common representation (ISO string) before comparisons.
- Ensure LOINC normalization for labs in general narrative, not only within strict sections.
- Confirm duplicate_lab_result is enabled in src/config/validators.json and the rule checks the intended keys.

## Sprint A+ Validator Enhancements (Verified)

- Gender-specific rules: verified warnings for male-only/female-only mismatches and pregnancy contraindications via evidence cues.
- Disease-specific (e.g., VIH): verified avoid (warning) and caution (info) issues for configured lists.
- Dose ranges extended (metformina, losartan, amlodipina): covered by existing dose_sanity tests.
- New tests: tests/unit/test_clinical_validator_gender_disease.py
- Status: Passing in latest run.
