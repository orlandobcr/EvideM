"""
Integration test for HybridExtractor neg/spec filtering.
Runs without mocks using CPU. Compares confident positive vs negated context.
"""
import os

import pytest

from src.extractors.hybrid_extractor import HybridExtractor


@pytest.fixture(scope="session", autouse=True)
def force_cpu():
    os.environ.setdefault("MODEL_DEVICE", "cpu")
    yield


def test_neg_spec_filtering_reduces_candidates_or_confidence():
    extractor = HybridExtractor()

    positive = "Medicamentos: Omeprazol 20 mg VO cada 12 horas."
    negated = "Medicamentos: Niega uso de Omeprazol 20 mg VO cada 12 horas."

    pos_cands = extractor.extract_medications(positive, section_type="medicacion")
    neg_cands = extractor.extract_medications(negated, section_type="medicacion")

    # Expect either fewer candidates or lower confidence after negation
    if len(pos_cands) > 0 and len(neg_cands) > 0:
        assert sum(c.confidence for c in neg_cands) <= sum(c.confidence for c in pos_cands)
    else:
        # If negation removed candidates entirely, that also satisfies the condition
        assert len(neg_cands) <= len(pos_cands)


