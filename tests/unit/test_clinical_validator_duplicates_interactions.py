from src.validators.clinical_validator import ClinicalValidator
from src.core.entities import ClinicalEvent, EventType, Evidence
import json
from pathlib import Path


def _load_rules():
    repo = Path(__file__).resolve().parents[2]
    return json.loads((repo / "src" / "config" / "validators.json").read_text(encoding="utf-8"))


def _mk_med(event_id: str, drug: str, ctx: str = "") -> ClinicalEvent:
    return ClinicalEvent(
        event_id=event_id,
        event_type=EventType.MEDICATION,
        attributes={"drug": drug, "drug_norm": drug.lower()},
        raw_text="",
        temporal=None,
        evidence=Evidence(text="", section="medicacion", span=(0, 0), context=ctx, extraction_method=None),
        confidence=0.9,
    )


def test_duplicate_medication_same_drug_no_date_flags_info():
    rules = _load_rules()
    # Ensure duplicate_medication is enabled in config; if missing, this is a defect.
    assert rules.get("duplicate_medication") is True
    v = ClinicalValidator(rules=rules)
    ev1 = _mk_med("d1", "warfarina")
    ev2 = _mk_med("d2", "warfarina")
    _, issues = v.validate([ev1, ev2])
    assert any(i.rule_name == "duplicate_medication" and i.severity in ("info", "warning") for i in issues)


def test_basic_drug_interaction_warfarina_metronidazol_warns():
    rules = _load_rules()
    # Interactions should be configured; if missing, this is a defect.
    assert isinstance(rules.get("interactions"), list)
    v = ClinicalValidator(rules=rules)
    ev1 = _mk_med("i1", "warfarina")
    ev2 = _mk_med("i2", "metronidazol")
    _, issues = v.validate([ev1, ev2])
    assert any("interaction" in i.rule_name for i in issues), f"Issues: {issues}"
