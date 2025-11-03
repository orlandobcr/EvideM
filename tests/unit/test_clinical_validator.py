from datetime import date
from src.validators.clinical_validator import ClinicalValidator
from src.core.entities import ClinicalEvent, EventType, TemporalInfo, Evidence
import json
from pathlib import Path


def _load_rules():
    repo = Path(__file__).resolve().parents[2]
    cfg = json.loads((repo / "src" / "config" / "validators.json").read_text(encoding="utf-8"))
    return cfg


def _mk_med_event(event_id: str, drug: str, context: str = "", attrs_extra=None):
    attrs = {"drug": drug, "drug_norm": drug.lower()}
    if attrs_extra:
        attrs.update(attrs_extra)
    ev = ClinicalEvent(
        event_id=event_id,
        event_type=EventType.MEDICATION,
        attributes=attrs,
        raw_text="",
        temporal=None,
        evidence=Evidence(text="", section="medicacion", span=(0, 0), context=context, extraction_method=None),
        confidence=0.9,
    )
    return ev


def test_validator_enforce_negation_drop():
    v = ClinicalValidator(rules={"enforce_negation_drop": True})
    ev = ClinicalEvent(
        event_id="m1",
        event_type=EventType.MEDICATION,
        attributes={"drug": "metformina", "negated": True},
        raw_text="",
        confidence=0.9,
    )
    kept, issues = v.validate([ev])
    assert kept == []
    assert any(i.rule_name == "enforce_negation_drop" for i in issues)


def test_validator_lab_sample_before_result_warning():
    v = ClinicalValidator(rules={"lab_sample_before_result": True})
    sample = ClinicalEvent(
        event_id="s1",
        event_type=EventType.LAB_ORDER,
        attributes={"test_name": "glucosa"},
        raw_text="",
        temporal=TemporalInfo(value=date(2025, 9, 13)),
        confidence=0.9,
    )
    result = ClinicalEvent(
        event_id="r1",
        event_type=EventType.LAB_RESULT,
        attributes={"test_name": "glucosa"},
        raw_text="",
        temporal=TemporalInfo(value=date(2025, 9, 12)),
        confidence=0.9,
    )
    kept, issues = v.validate([sample, result])
    assert len(kept) == 2  # validator adds issue but does not drop by default
    assert any(i.rule_name == "lab_sample_before_result" for i in issues)


def test_duplicate_medication_same_day_flagged():
    rules = _load_rules()
    v = ClinicalValidator(rules=rules)
    ev1 = _mk_med_event("m1", "metformina")
    ev2 = _mk_med_event("m2", "metformina")
    _, issues = v.validate([ev1, ev2])
    assert any(i.rule_name == "duplicate_medication" for i in issues)


def test_interactions_detected_from_rules():
    rules = _load_rules()
    v = ClinicalValidator(rules=rules)
    ev1 = _mk_med_event("m3", "warfarina")
    ev2 = _mk_med_event("m4", "ibuprofeno")
    _, issues = v.validate([ev1, ev2])
    assert any(i.rule_name == "drug_interaction" for i in issues)
