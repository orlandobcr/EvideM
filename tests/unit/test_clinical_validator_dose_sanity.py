from src.validators.clinical_validator import ClinicalValidator
from src.core.entities import ClinicalEvent, EventType


def test_dose_sanity_warns_for_out_of_range():
    rules = {"dose_sanity": {"metotrexato": {"min_mg": 2, "max_mg": 50}}}
    v = ClinicalValidator(rules=rules)

    # Event with standardized dose in mg and normalized drug name
    ev_ok = ClinicalEvent(
        event_id="m_ok",
        event_type=EventType.MEDICATION,
        attributes={"drug_norm": "metotrexato", "dose_value_std": 25, "dose_unit_std": "mg"},
        raw_text="",
        confidence=0.9,
    )
    ev_low = ClinicalEvent(
        event_id="m_low",
        event_type=EventType.MEDICATION,
        attributes={"drug_norm": "metotrexato", "dose_value_std": 1, "dose_unit_std": "mg"},
        raw_text="",
        confidence=0.9,
    )
    ev_high = ClinicalEvent(
        event_id="m_high",
        event_type=EventType.MEDICATION,
        attributes={"drug": "metotrexato", "dose_value_std": 80, "dose_unit_std": "mg"},
        raw_text="",
        confidence=0.9,
    )

    kept, issues = v.validate([ev_ok, ev_low, ev_high])
    # All events are kept; issues recorded for out-of-range doses
    assert len(kept) == 3
    names = [i.rule_name for i in issues]
    assert names.count("dose_sanity") >= 2
    # Ensure both low and high were flagged
    affected = [ev.event_id for iss in issues for ev in [ev_low, ev_high] if ev.event_id in iss.affected_events]
    assert "m_low" in affected and "m_high" in affected
