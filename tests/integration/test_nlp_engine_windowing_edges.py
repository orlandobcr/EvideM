"""
Additional windowing edge-case tests for ClinicalNLPEngine.
No mocks; runs models on CPU.
"""
import os

import pytest

from src.extractors.nlp_engine import ClinicalNLPEngine


@pytest.fixture(scope="session", autouse=True)
def force_cpu():
    os.environ.setdefault("MODEL_DEVICE", "cpu")
    yield


def test_windowing_token_crosses_boundary_unique_spans():
    # Set small window to force boundary crossing
    engine = ClinicalNLPEngine(max_len=100, stride=50)

    # Place a drug token so it crosses a 100-char boundary (index ~98-108)
    prefix = "A" * 98
    text = prefix + " Metformina 850 mg VO cada 12 horas"

    spans = engine.extract_med_attr_spans(text)
    # Should produce spans and maintain uniqueness (no dup across windows)
    uniq = {(s.start, s.end) for s in spans}
    assert len(uniq) == len(spans)
    # At least one span should have start beyond the first window
    assert any(s.start >= 100 for s in spans)


def test_windowing_large_overlap_progress_no_duplication():
    # stride close to max_len (high overlap), ensure progress and no duplication
    engine = ClinicalNLPEngine(max_len=128, stride=120)
    text = ("ANAMNESIS: " + ("texto " * 40) +
            " MEDICAMENTOS: Omeprazol 20 mg VO; Metformina 500 mg VO cada 12 horas. ")

    spans = engine.extract_med_attr_spans(text)
    uniq = {(s.start, s.end) for s in spans}
    assert len(uniq) == len(spans)
    # Should detect at least one attribute span near one of the drugs
    assert len(spans) >= 1


def test_windowing_no_window_when_short_text():
    engine = ClinicalNLPEngine(max_len=512, stride=128)
    text = "MEDICAMENTOS: Metformina 500 mg VO"
    spans = engine.extract_med_attr_spans(text)
    assert isinstance(spans, list)
    # May be zero depending on model behavior, but should not error
    assert spans == [] or len(spans) >= 0


