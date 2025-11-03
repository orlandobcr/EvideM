"""
Integration test for HybridExtractor combining regex + HF NER on real text.
No mocks; uses actual patterns and models.
"""
import os

import pytest

from src.extractors.hybrid_extractor import HybridExtractor


@pytest.fixture(scope="session", autouse=True)
def force_cpu():
    os.environ.setdefault("MODEL_DEVICE", "cpu")
    yield


def test_hybrid_medications_real_text():
    text = (
        "Paciente con diagnóstico de diabetes. Medicamentos: Metformina 850 mg VO cada 12 horas; "
        "Omeprazol 20 mg oral por 14 días."
    )

    extractor = HybridExtractor()
    meds = extractor.extract_medications(text)

    assert isinstance(meds, list)
    assert len(meds) >= 1

    # Expect at least Metformina in the results attributes or context
    # Candidate is a dataclass; access fields directly and attributes dict for drug
    joined = " ".join((c.context or "") + " " + (c.attributes.get("drug", "")) for c in meds).lower()
    assert "metformina" in joined


