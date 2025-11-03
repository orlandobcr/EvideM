import pytest
from datetime import date
from src.validators.clinical_validator import ClinicalValidator
from src.core.entities import ClinicalEvent, EventType, Evidence, ExtractionMethod


def _med_event(event_id: str, drug: str, dose_val, dose_unit, ctx: str = "") -> ClinicalEvent:
    ev = ClinicalEvent(
        event_id=event_id,
        event_type=EventType.MEDICATION,
        attributes={
            "drug": drug,
            "dose_value_std": dose_val,
            "dose_unit_std": dose_unit,
        },
        raw_text="",
        evidence=Evidence(text="", section="medicacion", span=(0, 0), context=ctx, extraction_method=ExtractionMethod.HYBRID),
        confidence=0.9,
    )
    return ev


def test_dose_ranges_out_of_range_warns():
    rules = {"dose_sanity": True, "dose_ranges": {"metotrexato": {"unit": "mg", "min": 2, "max": 50}}}
    v = ClinicalValidator(rules=rules)
    ev = _med_event("m1", "Metotrexato", 60, "mg")
    _, issues = v.validate([ev])
    assert any(i.rule_name == "dose_sanity" and i.severity in ("warning", "info") for i in issues)


def test_dose_ranges_in_range_no_issue():
    rules = {"dose_sanity": True, "dose_ranges": {"metotrexato": {"unit": "mg", "min": 2, "max": 50}}}
    v = ClinicalValidator(rules=rules)
    ev = _med_event("m1", "Metotrexato", 15, "mg")
    _, issues = v.validate([ev])
    assert not any(i.rule_name == "dose_sanity" for i in issues)


def test_dose_ranges_unit_mismatch_skips():
    rules = {"dose_sanity": True, "dose_ranges": {"metotrexato": {"unit": "mg", "min": 2, "max": 50}}}
    v = ClinicalValidator(rules=rules)
    ev = _med_event("m1", "Metotrexato", 15000, "mcg")
    _, issues = v.validate([ev])
    # unit mismatch -> skip check -> no dose_sanity issue
    assert not any(i.rule_name == "dose_sanity" for i in issues)
