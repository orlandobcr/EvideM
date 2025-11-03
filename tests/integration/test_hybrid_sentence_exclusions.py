"""
HybridExtractor default sentence-level exclusions (from EXCLUSION_SETTINGS).
No mocks; verify that cues in the same sentence exclude medications.
"""
import os

import pytest

from src.extractors.hybrid_extractor import HybridExtractor


@pytest.fixture(scope="session", autouse=True)
def force_cpu():
    os.environ.setdefault("MODEL_DEVICE", "cpu")
    yield


def test_hybrid_sentence_exclusion_same_sentence():
    text = (
        "MEDICAMENTOS: Paciente con alergia a Metformina 500 mg VO, no administrar."
    )
    extractor = HybridExtractor()
    meds = extractor.extract_medications(text, section_type="medicacion")
    # Expect zero due to sentence-level exclusion
    assert meds == []


def test_hybrid_sentence_exclusion_other_sentence_allows():
    text = (
        "ALERGIAS: Paciente con alergia a algunos fármacos.\n"
        "MEDICAMENTOS: Se prescribe Metformina 500 mg VO cada 12 horas."
    )
    extractor = HybridExtractor()
    meds = extractor.extract_medications(text, section_type="medicacion")
    # Should allow extraction; at least one candidate present
    assert isinstance(meds, list)
    assert len(meds) >= 1


