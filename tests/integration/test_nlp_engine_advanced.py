"""
Advanced integration tests for ClinicalNLPEngine:
- Windowed long-text handling
- Negation/speculation spans
- CHEM extraction with section gating + catalog checker

No mocks are used; tests run real HF models on CPU.
"""
import os

import pytest

from src.extractors.nlp_engine import ClinicalNLPEngine


@pytest.fixture(scope="session", autouse=True)
def force_cpu():
    os.environ.setdefault("MODEL_DEVICE", "cpu")
    yield


def test_windowing_handles_long_text_and_offsets():
    engine = ClinicalNLPEngine(max_len=256, stride=64)
    prefix = "A" * 700
    text = prefix + " Paciente con tratamiento: Metformina 850 mg VO cada 12 horas."

    med_attr_spans = engine.extract_med_attr_spans(text)
    # Should not error and should produce a list
    assert isinstance(med_attr_spans, list)
    # Expect at least one span beyond the window boundary (offset > 256)
    assert any(s.start > 256 for s in med_attr_spans)


def test_neg_spec_spans_detect_common_cues():
    engine = ClinicalNLPEngine()
    text = "Niega consumo de Omeprazol. No evidencia de uso de Metformina."

    neg_spans = engine.extract_neg_spec_spans(text)
    neg_map = engine.map_neg_spec(neg_spans)
    # We expect at least some neg/spec cue or scope spans present
    total_marks = sum(len(v) for v in neg_map.values())
    assert total_marks >= 1


def test_chem_gated_extraction_with_catalog():
    engine = ClinicalNLPEngine()
    text = "MEDICAMENTOS: Metformina 850 mg VO cada 12 horas. Omeprazol 20 mg oral."

    # Simple catalog checker constrained to known drug tokens
    def catalog_checker(token: str):
        return token.lower() in {"metformina", "omeprazol", "aspirina"}

    chem_spans = engine.extract_chem_spans(text, section_type="medicacion", catalog_checker=catalog_checker)
    # CHEM detection may vary, but with gating + catalog we expect at least one hit in this section
    assert isinstance(chem_spans, list)
    assert len(chem_spans) >= 1


