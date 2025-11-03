from src.validators.clinical_validator import ClinicalValidator
from src.core.entities import ClinicalEvent, EventType, Evidence
import json
from pathlib import Path


def _load_rules():
    repo = Path(__file__).resolve().parents[2]
    return json.loads((repo / "src" / "config" / "validators.json").read_text(encoding="utf-8"))


def _mk_med(eid: str, drug: str) -> ClinicalEvent:
    return ClinicalEvent(
        event_id=eid,
        event_type=EventType.MEDICATION,
        attributes={"drug": drug, "drug_norm": drug.lower()},
        raw_text="",
        temporal=None,
        evidence=Evidence(text="", section="medicacion", span=(0, 0), context="", extraction_method=None),
        confidence=0.9,
    )


def test_interactions_not_emitted_for_unrelated_pair():
    rules = _load_rules()
    v = ClinicalValidator(rules=rules)
    # Choose a pair not listed in interactions: paracetamol + amlodipina
    ev1 = _mk_med("u1", "paracetamol")
    ev2 = _mk_med("u2", "amlodipina")
    _, issues = v.validate([ev1, ev2])
    assert not any("interaction" in (i.rule_name or "") for i in issues), f"Unexpected interaction: {issues}"
