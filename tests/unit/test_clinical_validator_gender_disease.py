from src.validators.clinical_validator import ClinicalValidator
from src.core.entities import ClinicalEvent, EventType, Evidence
import json
from pathlib import Path


def _load_rules():
    repo = Path(__file__).resolve().parents[2]
    cfg = json.loads((repo / "src" / "config" / "validators.json").read_text(encoding="utf-8"))
    return cfg


def _mk_med_event(event_id: str, drug: str, context: str = "", attrs_extra=None) -> ClinicalEvent:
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
    # EventType.MEDICATION value should map to medication_administration in validator; ensure compatibility
    return ev


def test_gender_specific_male_only_for_female_patient():
    rules = _load_rules()
    v = ClinicalValidator(rules=rules, context={"gender": "F"})
    ev = _mk_med_event("m1", "tamsulosina", context="Tratamiento actual")
    _, issues = v.validate([ev])
    assert any(i.rule_name == "gender_specific" for i in issues)


def test_pregnancy_contraindicated_with_cues():
    rules = _load_rules()
    v = ClinicalValidator(rules=rules, context={"gender": "F"})
    ev = _mk_med_event("m2", "isotretinoína", context="Paciente gestante en embarazo, se indica tratamiento")
    _, issues = v.validate([ev])
    assert any(i.rule_name == "pregnancy_contraindicated" for i in issues)


def test_disease_specific_avoid_and_caution_for_VIH():
    rules = _load_rules()
    v = ClinicalValidator(rules=rules, context={"gender": "M", "diseases": ["VIH"]})
    ev_avoid = _mk_med_event("m3", "rifampicina", context="Paciente con VIH")
    ev_caution = _mk_med_event("m4", "estatina", context="Paciente con VIH")
    _, issues = v.validate([ev_avoid, ev_caution])
    names = [i.rule_name for i in issues]
    assert "disease_specific_avoid" in names
    assert "disease_specific_caution" in names
