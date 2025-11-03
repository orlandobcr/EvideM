"""
Integration tests for HybridExtractor normalization (dose standardization to mg).

No mocks; uses live pipeline on CPU.
"""
import os

import pytest

from src.extractors.hybrid_extractor import HybridExtractor


@pytest.fixture(scope="session", autouse=True)
def force_cpu():
    os.environ.setdefault("MODEL_DEVICE", "cpu")
    yield


def test_hybrid_dose_standardization_to_mg_simple():
    text = (
        "ANAMNESIS: Paciente con DM2.\n\n"
        "MEDICAMENTOS: Metformina 500 mg VO cada 12 horas.\n\n"
        "EVOLUCIÓN: control metabólico en curso."
    )

    extractor = HybridExtractor()
    cands = extractor.extract_medications(text, section_type="medicacion")

    assert isinstance(cands, list)
    assert len(cands) >= 1

    # Expect a candidate with standardized dose to mg
    any_std = any(
        c.attributes.get("dose_value_std") is not None and c.attributes.get("dose_unit_std") == "mg"
        for c in cands
    )
    assert any_std, "Expected at least one medication with standardized dose in mg"


